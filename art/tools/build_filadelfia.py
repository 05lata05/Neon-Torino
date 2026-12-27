"""Stadio Filadelfia, via Filadelfia 36 (A7): stand, rooms, both pitches, memorial square, to walk through. From the repository root:
    blender --background --python art/tools/build_filadelfia.py      (-- View [View]: only those pictures; -- none: only the files)

Real data (art/refs/Filadelfia/STUDY.md): outline of the grounds, pitches, stand, walls, fences and gates from OpenStreetMap (ways 481253195,
499538127, 499538129, 481253196, 5166513xx); from the general plan and the cross section published by Sport&Impianti: twelve steel frames 6.8 m
apart, heights (walkway 3.0 m, first floor 3.9, gallery 11.4, edge of the roof 18), about 14 rows of seats, six stairs, the way of the players
from the changing rooms below ground to the pitch, open terraces on three sides, stand of the second pitch, place of ticket office and remains of
the old curves. Colours, the letters TORINO FC in the seats, louvres, panels, leaning steles, lattice masts, obelisk from photographs that were
looked at and never copied. Heights read on the drawing, not written there: good to about 5%.
Invented: plan and furniture of every room (known: changing rooms of first team, youth team, visitors and referees, gym, press room; not where), the
stairs behind the terraces, number of steles (16) and their order, shape of the old curves above the ground, size of obelisk and ticket office.
Left out on purpose: crests and sponsors, the names of the players on the steles (only the teams and Superga are written). The two upper floors
are closed: at the opening in 2017 they were still an empty shell.

Frame: x east (towards via Giordano Bruno), y north (towards via Spano), z = 0 the street; pivot in the middle of the first pitch.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402

import nt_art as nt  # noqa: E402
import pool_parts as pp  # noqa: E402
from nt_art import Vector  # noqa: E402
from pool_parts import BULB, CONC, DARK, DECK, GREEN, PLASTER, STEEL, TIMBER, WHITE, Place, place, run  # noqa: E402

SITE, STAND = 'SM_Filadelfia', 'SM_Filadelfia_Stand'
FRAME = (918.45, 936.65), (-0.4403, 0.8977)
ALONG = (FRAME[1][1], -FRAME[1][0])
RED, SEAT, LIGHT, DARKER, PAVE = 'M_Panel_Granata', 'M_Seat_Granata', 'M_Turf_Mown_Light', 'M_Turf_Mown_Dark', 'M_Paving_Blocks'
BRICK, LINE, LINK, PAINT = 'M_Brick_Turin', 'M_Road_Paint_White', 'M_Chain_Link', 'M_Paint_White'
P = 0.05                                      # floors
PIT = (-57.4, -41.9, -41.4, 41.4)             # the basement: no ground there
FRAMES = [s * (3.43 + 6.83 * k) for s in (-1, 1) for k in range(6)]
END = 41.5                                    # half length of the stand
WAY, ROW0, TREAD, RISE, ROWS = 3.0, -45.0, 0.74, 0.6, 14
TOP, TOPX = WAY + RISE * ROWS, ROW0 - TREAD * ROWS
AISLES, FIRST = (-31.8, -18.2, -4.2, 4.2, 18.2, 31.8), 4  # stairs; first row above the way in, in the middle
LOW = -3.6                                    # floor of the basement
PATH = [(-57.9, 0.0, 1.0), (-59.0, 6.0, 1.15), (-59.8, 10.4, 1.25), (-59.95, 12.2, 1.25), (-59.5, 13.6, 1.25), (-58.4, 14.4, 1.2),
        (-50.0, 16.3, 0.85), (-42.1, 18.05, 0.45)]


def world(x, y):
    (cx, cy), f = FRAME
    return cx + ALONG[0] * x - f[0] * y, cy + ALONG[1] * x - f[1] * y


def letters(a, body, size, at, right, up, mat):
    """Flat letters on any plane."""
    curve = bpy.data.curves.new('text', 'FONT')
    curve.body, curve.size, curve.align_x, curve.align_y, curve.resolution_u = body, size, 'CENTER', 'CENTER', 1
    ob = bpy.data.objects.new('text', curve)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    r, u = Vector(right).normalized(), Vector(up).normalized()
    b = nt.bmesh.new()
    vs = [b.verts.new(Vector(at) + r * v.co.x + u * v.co.y) for v in me.vertices]
    for f in me.polygons:
        b.faces.new([vs[i] for i in f.vertices])
    a._add(b, mat, smooth=False)
    bpy.data.objects.remove(ob)


def back(z):
    """x of the steel frames at a height."""
    for (x0, z0, _a), (x1, z1, _b) in zip(PATH[:4], PATH[1:4]):
        if z <= z1:
            return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
    return PATH[3][0]


def red_wall(a, *args, **kw):
    """A wall whose windows and doors have the maroon frames of the stadium."""
    old, pp.STEEL = pp.STEEL, RED
    a.wall(*args, **kw)
    pp.STEEL = old


def link_fence(a, p, q, high=2.5, z=P, gate=None):
    d = math.dist(p, q)
    ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
    parts = [(0, d)] if not gate else [(0, gate[0]), (gate[1], d)]
    for s0, s1 in parts:
        if s1 - s0 < 0.1:
            continue
        u, v = (p[0] + ux * s0, p[1] + uy * s0), (p[0] + ux * s1, p[1] + uy * s1)
        a.quad([(*u, z), (*v, z), (*v, z + high), (*u, z + high)], LINK, uvs=[(0, 0), (s1 - s0, 0), (s1 - s0, high), (0, high)])
        n = max(1, round((s1 - s0) / 3))
        for k in range(n + 1):
            x, y = u[0] + (v[0] - u[0]) * k / n, u[1] + (v[1] - u[1]) * k / n
            a.box((0.06, 0.06, high), (x, y, z + high / 2), GREEN)
        a.tube([(*u, z + high), (*v, z + high)], 0.03, GREEN, seg=4)
        w = (-uy * 0.05, ux * 0.05)
        a.collide_hull([(c[0] + s * w[0], c[1] + s * w[1], h) for c in (u, v) for s in (-1, 1) for h in (z, z + high)])


# ---------------------------------------------------------------- pitches
def patch(a, x0, x1, y0, y1, mat, z=P):
    a.block(x0, x1, y0, y1, z - 0.2, z, mat, False)
    a.block(x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, z - 0.2, z, None)


def pitch(a, grass, cx, cy, hx, hy):
    """Mown stripes, white lines, goals, flags; the long side runs along y."""
    x0, x1, y0, y1 = grass
    n = 10
    for k in range(n):
        patch(a, x0, x1, y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n, (LIGHT, DARKER)[k % 2])
    z, w = P + 0.006, 0.12

    def bar(ax, ay, bx, by):
        a.box((abs(bx - ax) + w, abs(by - ay) + w, 0.004), (cx + (ax + bx) / 2, cy + (ay + by) / 2, z), LINE)

    def bow(px, py, r, t0, t1):
        m = max(6, int(abs(t1 - t0) * r / 0.7))
        for i in range(m):
            t = [t0 + (t1 - t0) * (i + j) / m for j in (0, 1)]
            a.quad([(cx + px + math.cos(b) * q, cy + py + math.sin(b) * q, z + 0.002) for b, q in ((t[0], r - w / 2), (t[0], r + w / 2), (t[1], r + w / 2), (t[1], r - w / 2))], LINE)
    for s in (-1, 1):
        bar(s * hx, -hy, s * hx, hy)
        bar(-hx, s * hy, hx, s * hy)
        for half, deep in ((20.16, 16.5), (9.16, 5.5)):
            bar(-half, s * (hy - deep), half, s * (hy - deep))
            for q in (-1, 1):
                bar(q * half, s * hy, q * half, s * (hy - deep))
        a.box((0.22, 0.22, 0.004), (cx, cy + s * (hy - 11), z), LINE)
        t = math.acos(5.5 / 9.15)
        c = -math.pi / 2 if s > 0 else math.pi / 2
        bow(0, s * (hy - 11), 9.15, c - t, c + t)
        for q in (-1, 1):
            t0 = {(1, 1): math.pi, (-1, 1): 1.5 * math.pi, (1, -1): 0.5 * math.pi, (-1, -1): 0.0}[(q, s)]
            bow(q * hx, s * hy, 1.0, t0, t0 + math.pi / 2)
            a.cyl(0.018, 1.5, (cx + q * hx, cy + s * hy, P + 0.75), PAINT, seg=6)
            a.quad([(cx + q * hx, cy + s * hy, P + v) for v in (1.5, 1.2)] + [(cx + q * (hx - 0.4), cy + s * hy, P + 1.35)], RED, both=True)
        # goal
        gy = cy + s * hy
        a.tube([(cx - 3.66, gy, P), (cx - 3.66, gy, P + 2.44), (cx + 3.66, gy, P + 2.44), (cx + 3.66, gy, P)], 0.06, PAINT, seg=8)
        for q in (-3.66, 3.66):
            a.quad([(cx + q, gy, P), (cx + q, gy + s * 2.0, P), (cx + q, gy + s * 1.0, P + 2.44), (cx + q, gy, P + 2.44)], LINK, uvs=[(0, 0), (2, 0), (1, 2.4), (0, 2.4)])
            a.tube([(cx + q, gy, P + 2.44), (cx + q, gy + s * 1.0, P + 2.44), (cx + q, gy + s * 2.0, P)], 0.025, PAINT, seg=5)
            a.collide((0.12, 2.0, 2.44), (cx + q, gy + s * 1.0, P + 1.22))
        a.quad([(cx - 3.66, gy + s * 2.0, P), (cx + 3.66, gy + s * 2.0, P), (cx + 3.66, gy + s * 1.0, P + 2.44), (cx - 3.66, gy + s * 1.0, P + 2.44)], LINK, uvs=[(0, 0), (7.3, 0), (7.3, 2.6), (0, 2.6)])
        a.quad([(cx - 3.66, gy, P + 2.44), (cx + 3.66, gy, P + 2.44), (cx + 3.66, gy + s, P + 2.44), (cx - 3.66, gy + s, P + 2.44)], LINK, uvs=[(0, 0), (7.3, 0), (7.3, 1), (0, 1)])
        a.collide((7.3, 0.12, 2.2), (cx, gy + s * 1.9, P + 1.1))
    bar(-hx, 0, hx, 0)
    bow(0, 0, 9.15, 0, 2 * math.pi)
    a.cyl(0.13, 0.004, (cx, cy, z + 0.002), LINE, seg=10)


def ground(a):
    """Everything one walks on, but for the hole of the basement."""
    pitch(a, (-41.9, 36.8, -56.2, 56.2), 0, 0, 34, 52.5)
    pitch(a, (-147.6, -78.4, -46.3, 66.6), -112.3, 10.1, 32.5, 52.5)
    x0, x1, y0, y1 = PIT
    # a little past the edge of the opening: no crack at the gates
    for p in ((-149.4, -147.6, -47.8, 68.7), (-147.6, -78.4, 66.6, 68.7), (-147.6, -98.4, -47.8, -46.3), (-98.4, -78.4, -67.3, -46.3),
              (-78.4, x0, -67.3, 68.7), (x0, x1, y1, 68.7), (x0, x1, -67.3, y0), (x1, 49.4, 56.2, 68.7), (x1, 49.4, -67.3, -56.2), (36.8, 49.4, -56.2, 56.2)):
        patch(a, *p, PAVE)
    for s in (-1, 1):  # benches of the two teams
        y0, y1 = s * 14 - 4, s * 14 + 4
        for k in range(7):
            t = [math.pi * (0.5 + 0.5 * (k + j) / 7) for j in (0, 1)]
            q = [(-40.0 + 1.0 * math.cos(b), P + 0.9 + 1.2 * math.sin(b)) for b in t]
            a.quad([(q[0][0], y0, q[0][1]), (q[0][0], y1, q[0][1]), (q[1][0], y1, q[1][1]), (q[1][0], y0, q[1][1])], 'M_Polycarbonate', both=True)
        a.box((0.06, 8, 0.9), (-41.0, s * 14, P + 0.45), RED)
        for y in (y0, s * 14, y1):
            a.tube([(-40.0 + 1.0 * math.cos(math.pi * (0.5 + k / 12)), y, P + 0.9 + 1.2 * math.sin(math.pi * (0.5 + k / 12))) for k in range(7)] + [(-41.0, y, P)], 0.03, PAINT, seg=5)
        for k in range(12):
            y = y0 + 0.5 + 0.636 * k
            a.box((0.45, 0.45, 0.08), (-40.55, y, P + 0.45), SEAT).box((0.08, 0.45, 0.55), (-40.8, y, P + 0.75), SEAT)
        a.box((0.1, 7.6, 0.4), (-40.6, s * 14, P + 0.2), STEEL)
        a.collide((0.7, 8, 1.6), (-40.7, s * 14, P + 0.8))


# ---------------------------------------------------------------- open terraces
def terrace(a, at, u0, u1, aisles, stairs, rows=5, first=1.3, rise=0.45, label=None):
    """Bare concrete steps; at(u, d): along the pitch, away from it. A walkway on top, with stairs down on the back."""
    def bl(p, q, d0, d1, z0, z1, mat, hard=True):
        (ax, ay), (bx, by) = at(p, d0), at(q, d1)
        a.block(ax, bx, ay, by, z0, z1, mat, hard)

    def line(p, q, z, high=1.05):
        a.rail(at(*p), at(*q), z, high, GREEN)
    top = first + rise * (rows - 1)
    deep = 0.8 * rows + 1.6
    for i in range(rows):
        z = first + rise * i
        bl(u0, u1, 0.8 * i, 0.8 * (i + 1) if i < rows - 1 else deep, 0, z, CONC)
    for c in aisles:
        for i in range(1, rows):
            z = first + rise * i
            bl(c - 0.6, c + 0.6, 0.8 * i - 0.4, 0.8 * i, z - rise, z - rise / 2, CONC, False)
        a.collide_hull([(*at(c + s, d), z) for s in (-0.6, 0.6) for d, z in ((0.1, first), (0.1, first - 0.3), (0.8 * (rows - 1) + 0.1, top), (0.8 * (rows - 1) + 0.1, first - 0.3))])
    line((u0, 0.06), (u1, 0.06), first, 0.5)
    for u in (u0, u1):
        line((u, 0.8 * (rows - 1)), (u, deep), top)
    cuts = [u0]
    for c in stairs:  # a landing and one flight down along the back
        s = 1 if c < u1 - 10 else -1
        cuts += sorted((c, c + 1.5))
        bl(c, c + 1.5, deep, deep + 1.4, 0, top, CONC)
        lo, hi = (c + 1.5, c + 1.5 + 5.4) if s > 0 else (c - 5.4, c)
        n = 18
        for k in range(n):
            t0, t1 = (k / n, (k + 1) / n) if s < 0 else (1 - (k + 1) / n, 1 - k / n)
            bl(lo + (hi - lo) * t0, lo + (hi - lo) * t1, deep, deep + 1.4, 0, P + (top - P) * (k + 1) / n, CONC, False)
        ends = ((lo, top), (hi, P)) if s > 0 else ((hi, top), (lo, P))
        a.collide_hull([(*at(u, d), z) for d in (deep, deep + 1.4) for u, h in ends for z in (h, -0.1)])
        for d in (deep + 1.35,):
            a.tube([(*at(ends[0][0], d), top + 1.0), (*at(ends[1][0], d), P + 1.0)], 0.03, GREEN, seg=5)
            for k in range(7):
                t = k / 6
                a.cyl(0.02, 1.0, (*at(ends[0][0] + (ends[1][0] - ends[0][0]) * t, d), top + (P - top) * t + 0.5), GREEN, seg=4)
        line((c, deep + 1.35), (c + 1.5, deep + 1.35), top)
        line((c if s > 0 else c + 1.5, deep), (c if s > 0 else c + 1.5, deep + 1.35), top)
    cuts.append(u1)
    for p, q in zip(cuts[::2], cuts[1::2]):
        if q - p > 0.3:
            line((p, deep - 0.05), (q, deep - 0.05), top)
    if label:
        um = (u0 + u1) / 2
        (ax, ay), (bx, by) = at(um, 0), at(um, 1)
        out = (ax - bx, ay - by, 0)
        (cx, cy) = at(um, -0.02)
        a.box((0.03, 46, 1.05) if abs(out[0]) > 0.5 else (46, 0.03, 1.05), (cx, cy, 0.68), RED)
        letters(a, label, 1.0, (*at(um, -0.05), 0.68), Vector((0, 0, 1)).cross(Vector(out)), (0, 0, 1), PAINT)


def terraces(a):
    terrace(a, lambda u, d: (37.9 + d, u), -55, 55, (-40, -20, 0, 20, 40), (-46, -8, 30), label='C U O R E   G R A N A T A')
    terrace(a, lambda u, d: (u, -57.6 - d), -28, 35, (-16, 0, 16), (-22, 12))
    terrace(a, lambda u, d: (u, 57.6 + d), -28, 35, (-16, 0, 16), (-22, 12))
    # stand of the second pitch
    y0, y1 = -38, 42
    for i in range(3):
        a.block(-77.6 + 0.8 * i, -76.8 + 0.8 * i if i < 2 else -74.4, y0, y1, 0, 0.45 * (i + 1), CONC)
    gaps = (-22, 2, 26)
    last = y0
    for c in gaps:
        a.rail((-74.45, last), (-74.45, c - 0.8), 1.35, 1.05, GREEN)
        last = c + 0.8
        a.flight(-73.0, -74.4, c - 0.8, c + 0.8, P, 1.35, 7, 'x', CONC)
        a.collide_hull([(x, y, z) for y in (c - 0.7, c + 0.7) for x, z in ((-78.6, P), (-78.6, -0.1), (-76.0, 1.36), (-76.0, -0.1))])
        for x, z in ((-78.0, 0.25), (-77.2, 0.67), (-76.4, 1.12)):
            a.block(x, x + 0.4, c - 0.7, c + 0.7, z - 0.22, z, CONC, False)
    a.rail((-74.45, last), (-74.45, y1), 1.35, 1.05, GREEN)
    for y in (y0, y1):
        a.rail((-76.0, y), (-74.45, y), 1.35, 1.05, GREEN)


# ---------------------------------------------------------------- the old stadium
def old_curve(a, s):
    """What is left of a curve of 1926-32: steps of old concrete on brick piers, closed to the public. s: -1 south, 1 north."""
    inner = [(-45.6, 52.6), (-41.4, 54.2), (-38.0, 57.2)]
    outer = [(-55.2, 60.2), (-49.6, 64.4), (-43.6, 67.2)]
    n, z0, z1 = 13, 1.5, 7.4
    old = 'M_Concrete_Stadium'

    def pt(j, t):
        return inner[j][0] + (outer[j][0] - inner[j][0]) * t, s * (inner[j][1] + (outer[j][1] - inner[j][1]) * t)

    def face(points, mat):
        a.quad(points if s < 0 else points[::-1], mat)
    for j in (0, 1):
        for i in range(n):
            p, q, r, t = pt(j, i / n), pt(j + 1, i / n), pt(j + 1, (i + 1) / n), pt(j, (i + 1) / n)
            z, lower = z0 + (z1 - z0) * (i + 1) / n, z0 + (z1 - z0) * i / n
            face([(*p, z), (*t, z), (*r, z), (*q, z)][::-1], old)
            face([(*p, lower), (*p, z), (*q, z), (*q, lower)][::-1], old)
        p, q = pt(j, 0), pt(j + 1, 0)
        face([(*p, 0), (*p, z0), (*q, z0), (*q, 0)][::-1], BRICK)
        r, t = pt(j, 1), pt(j + 1, 1)
        face([(*r, 0), (*t, 0), (*t, z1 - 3.2), (*r, z1 - 3.2)][::-1], 'M_Paint_Black')
        # outside: brick piers, a band of brick above the dark openings, concrete edge
        d = math.dist(r, t)
        ux, uy = (t[0] - r[0]) / d, (t[1] - r[1]) / d
        nx, ny = (uy, -ux) if (uy * r[0] - ux * (r[1] - s * 40)) > (uy * inner[j][0] - ux * (s * inner[j][1] - s * 40)) else (-uy, ux)

        def slab(u0, u1, out, h0, h1, mat):
            pts = [(r[0] + ux * u + nx * o, r[1] + uy * u + ny * o) for u, o in ((u0, 0), (u1, 0), (u1, out), (u0, out))]
            b = nt.bmesh.new()
            lo, hi = [b.verts.new((*v, h0)) for v in pts], [b.verts.new((*v, h1)) for v in pts]
            for f in (lo[::-1], hi, *([lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]] for k in range(4))):
                b.faces.new(f)
            nt.bmesh.ops.recalc_face_normals(b, faces=b.faces)
            a._add(b, mat, smooth=False)
        m = 3
        for k in range(m + 1):
            u = 0.3 + (d - 0.6) * k / m
            slab(u - 0.3, u + 0.3, 0.45, 0, z1 - 0.3, BRICK)
        slab(0, d, 0.2, z1 - 3.2, z1 - 0.3, BRICK)
        slab(0, d, 0.55, z1 - 0.3, z1 + 0.05, old)
        slab(0, d, 0.12, z1 + 0.05, z1 + 0.9, old)
        ring = [pt(j, 0), pt(j + 1, 0), pt(j + 1, 1), pt(j, 1)]
        a.collide_hull([(*v, z) for k, v in enumerate(ring) for z in (0, z0 if k < 2 else z1 + 0.9)])
    for j in (0, 2):  # broken ends
        pts = [(*pt(j, 0), 0), (*pt(j, 0), z0)]
        for i in range(n):
            h = z0 + (z1 - z0) * (i + 1) / n
            pts += [(*pt(j, i / n), h), (*pt(j, (i + 1) / n), h)]
        pts.append((*pt(j, 1), 0))
        for i in range(n):
            u, v = pt(j, i / n), pt(j, (i + 1) / n)
            h = z0 + (z1 - z0) * (i + 1) / n
            for q in ([(*u, 0), (*v, 0), (*v, h), (*u, h)], [(*u, 0), (*u, h), (*v, h), (*v, 0)]):
                a.quad(q, BRICK if i % 5 else old)
    ring = [(-57.4, s * 53.0), (-46.0, s * 51.2), (-39.8, s * 53.2)]
    for p, q in zip(ring, ring[1:]):
        link_fence(a, p, q, 2.0)
    link_fence(a, (-57.4, s * 53.0), (-57.4, s * 62.0), 2.0)
    link_fence(a, (-57.4, s * 62.0), (-51.5, s * 66.6), 2.0)
    link_fence(a, (-36.6, s * 58.4), (-36.6, s * 66.6), 2.0)


def memory(a):
    """The square: steles, obelisk, ticket office."""
    tilt = math.radians(16)  # towards the stand
    names = {0: "CAMPIONI D'ITALIA 1927-28", 1: 'CADUTI A SUPERGA', 15: "CAMPIONI D'ITALIA 1975-76"}
    lean = (math.sin(tilt), 0, math.cos(tilt))
    for k in range(16):
        y, x = -37.5 + 5.2 * k, -72.0
        for s in (-1, 1):  # two sheets with a slot between
            a.box((0.95, 0.1, 7.0), (x + 3.4 * lean[0], y + 0.13 * s, P + 3.4 * lean[2]), RED, rot=(0, 16, 0))
        a.box((0.8, 0.2, 0.3), (x, y, P + 0.1), STEEL)
        a.collide_hull([(x + t + h * math.tan(tilt), y + s * 0.2, P + h) for s in (-1, 1) for t in (-0.48, 0.48) for h in (0, 6.7)])
        if k in names:  # read from below upwards, from the street
            c = (x + 3.7 * lean[0], y - 0.195, P + 3.7 * lean[2])
            letters(a, names[k], 0.36 if len(names[k]) > 17 else 0.44, c, lean, (-lean[2], 0, lean[0]), PAINT)
    # obelisk: a stepped base, four piers with slits, a heavy top
    ox, oy, st = -82.6, -63.6, 'M_Stone_Light'
    a.block(ox - 1.5, ox + 1.5, oy - 1.5, oy + 1.5, 0, 0.7, st)
    a.block(ox - 1.2, ox + 1.2, oy - 1.2, oy + 1.2, 0.7, 2.2, st)
    a.block(ox - 0.95, ox + 0.95, oy - 0.95, oy + 0.95, 2.2, 2.5, st, False)
    for s in (-1, 1):
        for t in (-1, 1):
            a.block(ox + s * 0.27, ox + s * 0.72, oy + t * 0.27, oy + t * 0.72, 2.5, 6.3, st, False)
    a.block(ox - 0.5, ox + 0.5, oy - 0.5, oy + 0.5, 2.5, 6.3, 'M_Plaster_Ochre')
    a.block(ox - 0.85, ox + 0.85, oy - 0.85, oy + 0.85, 6.3, 6.6, st)
    a.block(ox - 0.65, ox + 0.65, oy - 0.65, oy + 0.65, 6.6, 6.9, st, False)
    for k in range(5):  # Greek key, simplified to a row of squares
        a.box((0.22, 0.04, 0.22), (ox - 0.8 + 0.4 * k, oy - 1.21, 1.85), 'M_Plaster_Ochre')
    # ticket office of 1928: one low row with its windows
    x0, x1, y0, y1 = -84.4, -81.8, -60.5, -51.6
    a.block(x0, x1, y0, y1, 0, 3.1, 'M_Plaster_Ochre')
    a.block(x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, 3.1, 3.3, st, False)
    a.block(x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.6, st, False)
    for k in range(5):
        y = y0 + 1.0 + 1.72 * k
        a.box((0.06, 0.8, 1.1), (x1 + 0.02, y, 1.75), DARK).box((0.12, 1.0, 0.1), (x1 + 0.04, y, 1.15), st).box((0.1, 1.0, 0.12), (x1 + 0.03, y, 2.36), st)
        for t in (-0.2, 0, 0.2):
            a.box((0.03, 0.03, 1.1), (x1 + 0.07, y + t, 1.75), GREEN)
    letters(a, 'BIGLIETTERIA', 0.42, (x1 + 0.05, (y0 + y1) / 2, 2.78), (0, 1, 0), (0, 0, 1), RED)


def mast(a, x, y, high=12.0, wide=0.8):
    """Lattice mast of the ball nets."""
    h = wide / 2
    for i in (-1, 1):
        for j in (-1, 1):
            a.box((0.09, 0.09, high), (x + i * h, y + j * h, high / 2), STEEL)
    n = 8
    for k in range(n):
        z0, z1 = high * k / n, high * (k + 1) / n
        f = 1 if k % 2 else -1
        for j in (-1, 1):
            a.tube([(x - f * h, y + j * h, z0), (x + f * h, y + j * h, z1)], 0.03, STEEL, seg=4)
            a.tube([(x + j * h, y - f * h, z0), (x + j * h, y + f * h, z1)], 0.03, STEEL, seg=4)
        for j in (-1, 1):
            a.box((wide, 0.05, 0.05), (x, y + j * h, z1), STEEL).box((0.05, wide, 0.05), (x + j * h, y, z1), STEEL)
    a.block(x - 0.6, x + 0.6, y - 0.6, y + 0.6, 0, 0.35, CONC)
    a.collide((wide, wide, high), (x, y, high / 2))


def around(a):
    for s in (-1, 1):
        y = s * 66.3
        xs = [-30.5 + 10.4 * k for k in range(8)]
        for x in xs:
            mast(a, x, y)
        for z in (5.0, 8.5, 11.9):
            a.tube([(xs[0], y, z), (xs[-1], y, z)], 0.035 if z > 11 else 0.015, STEEL, seg=4)
        for k in range(1, 40):
            x = xs[0] + (xs[-1] - xs[0]) * k / 40
            a.tube([(x, y, 5.0), (x, y, 11.9)], 0.008, STEEL, seg=3)
    for x in (-147.9, -78.0):  # lights of the second pitch
        for y in (-24, 10, 44):
            if x < -100 or y != 10:
                a.cyl(0.14, 14, (x, y, 7), STEEL, seg=8, r2=0.08)
                a.collide((0.3, 0.3, 14), (x, y, 7))
                a.box((0.3, 2.2, 0.12), (x, y, 14), STEEL)
                s = 1 if x < -100 else -1
                for t in (-0.75, 0, 0.75):
                    a.box((0.12, 0.6, 0.5), (x + s * 0.25, y + t, 14.3), 'M_Paint_Black', rot=(0, s * 30, 0))
                    a.box((0.02, 0.5, 0.4), (x + s * 0.33, y + t, 14.27), BULB, rot=(0, s * 30, 0))
    # old wall of brick on the two streets, with the piers of 1926
    for x0, x1, y in ((-32.4, 42.8, -67.05), (-61.8, 42.4, 68.45)):
        a.block(x0, x1, y - 0.15, y + 0.15, 0, 2.4, BRICK)
        a.block(x0 - 0.05, x1 + 0.05, y - 0.22, y + 0.22, 2.4, 2.52, CONC, False)
        n = round((x1 - x0) / 5)
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n
            a.block(x - 0.25, x + 0.25, y - 0.24, y + 0.24, 0, 2.62, BRICK, False)
    link_fence(a, (49.3, -67.0), (49.3, 68.4))
    link_fence(a, (42.8, -67.0), (49.3, -67.0), gate=(1.4, 5.0))
    link_fence(a, (42.4, 68.4), (49.3, 68.4), gate=(1.4, 5.0))
    link_fence(a, (-149.3, -47.8), (-149.3, 68.4))
    link_fence(a, (-149.3, 68.4), (-75.5, 68.4))
    link_fence(a, (-149.3, -47.8), (-98.4, -47.8))
    link_fence(a, (-98.4, -47.8), (-98.4, -51.2))
    link_fence(a, (-98.4, -51.2), (-84.4, -51.2))
    link_fence(a, (-78.0, -46.4), (-78.0, -38.0))
    # gates: maroon leaves, open
    for x0, x1, y, g0, g1 in ((-81.8, -57.4, -51.0, -70.5, -64.5), (-75.5, -61.8, 68.3, -71.2, -65.2)):
        for p, q in ((x0, g0), (g1, x1)):
            for z in (0.2, 2.35):
                a.box((q - p, 0.06, 0.06), ((p + q) / 2, y, z), RED)
            n = round((q - p) / 0.16)
            for k in range(n + 1):
                a.box((0.025, 0.025, 2.3), (p + (q - p) * k / n, y, 1.25), RED)
            a.collide((q - p, 0.12, 2.4), ((p + q) / 2, y, 1.2))
        for x in (g0, g1):
            a.block(x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0, 2.7, RED)
            s = 1 if y < 0 else -1
            for z in (0.2, 2.35):
                a.box((0.06, 2.8, 0.06), (x, y + s * 1.6, z), RED)
            for k in range(18):
                a.box((0.025, 0.025, 2.2), (x, y + s * (0.3 + 0.16 * k), 1.25), RED)
            a.collide((0.1, 2.8, 2.3), (x, y + s * 1.6, 1.2))


# ---------------------------------------------------------------- the stand
FONT = {'T': ('#####', '..#..', '..#..', '..#..', '..#..'), 'O': ('#####', '#...#', '#...#', '#...#', '#####'), 'R': ('####.', '#...#', '####.', '#..#.', '#...#'),
        'I': ('.###.', '..#..', '..#..', '..#..', '.###.'), 'N': ('#...#', '##..#', '#.#.#', '#..##', '#...#'), 'F': ('#####', '#....', '###..', '#....', '#....'),
        'C': ('#####', '#....', '#....', '#....', '#####')}
SIGN = (('T', -28.4), ('O', -22.0), ('R', -14.8), ('I', -8.4), ('N', 8.4), ('O', 14.8), ('F', 22.0), ('C', 28.4))


def white_seat(y, i):
    """The letters are read from the pitch: left is south. Two rows and one metre for every point."""
    r = 4 - (i - 2) // 2
    if not 2 <= i < 12:
        return False
    for c, at in SIGN:
        k = math.floor(y - at + 2.5)
        if 0 <= k < 5 and FONT[c][r][k] == '#':
            return True
    return False


def seats(a):
    groups = {SEAT: [], 'M_Seat_Grey': []}
    marks = [-END + 0.4] + [v for c in AISLES for v in (c - 0.62, c + 0.62)] + [END - 0.4]
    for i in range(ROWS):
        x, z = ROW0 - TREAD * i, WAY + RISE * (i + 1)
        for y0, y1 in zip(marks[::2], marks[1::2]):
            vip = y0 < 0 < y1
            if vip and i < FIRST:
                continue
            w = 0.62 if vip else 0.5
            n = int((y1 - y0) / w)
            for k in range(n):
                y = (y0 + y1) / 2 + (k - (n - 1) / 2) * w
                groups['M_Seat_Grey' if vip or white_seat(y, i) else SEAT].append((x, y, z))
    for mat, all_ in groups.items():
        b = nt.bmesh.new()
        for x, y, z in all_:
            for q in (((-0.22, 0.28, 0.42), (0.22, 0.28, 0.42), (0.22, 0.62, 0.39), (-0.22, 0.62, 0.39)),
                      ((-0.22, 0.28, 0.32), (0.22, 0.28, 0.32), (0.22, 0.28, 0.42), (-0.22, 0.28, 0.42)),
                      ((-0.22, 0.60, 0.38), (0.22, 0.60, 0.38), (0.22, 0.68, 0.78), (-0.22, 0.68, 0.78)),
                      ((0.22, 0.65, 0.30), (-0.22, 0.65, 0.30), (-0.22, 0.70, 0.78), (0.22, 0.70, 0.78))):
                b.faces.new([b.verts.new((x - d, y + s, z + h)) for s, d, h in q])
        a._add(b, mat, smooth=False)
    print('   seats:', {k: len(v) for k, v in groups.items()})


def rows(a):
    for i in range(ROWS):
        x, z = ROW0 - TREAD * i, WAY + RISE * (i + 1)
        for y0, y1 in ((-END, -1.8), (1.8, END)) if i < FIRST else ((-END, END),):
            a.block(x - TREAD - 0.05, x, y0, y1, z - RISE - 0.14, z, CONC, False)
        for c in AISLES:
            a.block(x, x + 0.36, c - 0.6, c + 0.6, z - RISE, z - RISE / 2, CONC, False)
            a.box((0.05, 1.1, 0.006), (x - 0.05, c, z + 0.003), LINE)
    slope = RISE / TREAD

    def wedge(y0, y1, d0, lift, d1=TREAD * ROWS, low=0.9):
        """A slope over the steps from d0 to d1 (metres behind the first riser)."""
        pts = []
        for y in (y0, y1):
            for d in (d0, d1):
                z = WAY + slope * d + 0.35 + lift
                pts += [(ROW0 - d, y, min(z, TOP + lift)), (ROW0 - d, y, WAY + slope * d + 0.35 - low)]
            if not lift:
                pts.append((ROW0 - d1 + 0.43, y, TOP))
        a.collide_hull(pts)
    wedge(-END, -1.8, -0.43, 0)
    wedge(1.8, END, -0.43, 0)
    wedge(-1.8, 1.8, TREAD * FIRST, 0)
    marks = [-END] + [v for c in AISLES for v in (c - 0.65, c + 0.65)] + [END]
    for y0, y1 in zip(marks[::2], marks[1::2]):
        for p, q, d in ((y0, y1, 0.25),) if not y0 < 0 < y1 else ((y0, -1.8, 0.25), (1.8, y1, 0.25), (-1.8, 1.8, TREAD * FIRST + 0.1)):
            wedge(p, q, d, 0.6, TREAD * ROWS - 0.1, 0.4)
    for c in (-18.2, 18.2, -31.8, 31.8, -4.2, 4.2):  # hand rails in the middle of the stairs' upper half
        a.tube([(ROW0 - 5.2, c + 0.58, WAY + slope * 5.2 + 1.2), (TOPX + 0.3, c + 0.58, TOP + 1.0)], 0.025, STEEL, seg=5)
        for t in (0, 0.5, 1):
            x = ROW0 - 5.2 + (TOPX + 0.3 - ROW0 + 5.2) * t
            z = WAY + slope * (ROW0 - x)
            a.cyl(0.02, 1.0, (x, c + 0.58, z + 0.7), STEEL, seg=5)


def middle(a):
    """The way in under the middle seats: public stair up to the walkway, players' stair down to the changing rooms."""
    for s in (-1, 1):
        a.block(-50.4, -42.2, s * 1.7, s * 1.85, LOW, WAY - 0.02, PLASTER)
        for i in range(8):
            x, z = ROW0 - TREAD * i, WAY + RISE * (i + 1)
            a.block(x - TREAD, x, s * 1.72, s * 1.86, WAY - 0.1, z + 1.0 if i < FIRST else z - 0.15, RED)
    a.block(ROW0 - TREAD * FIRST - 0.06, ROW0 - TREAD * FIRST + 0.06, -1.8, 1.8, WAY + RISE * FIRST - 0.1, WAY + RISE * (FIRST + 1) + 0.9, RED)
    a.block(-50.5, -50.35, -1.8, 1.8, 3.6, 7.0, RED)
    a.flight(-50.4, -45.0, -1.7, 1.7, P, WAY, 18, 'x', CONC)
    a.flight(-48.6, -42.3, -1.7, 1.7, LOW, P, 22, 'x', CONC)
    for s in (-1, 1):
        a.tube([(-50.4, s * 1.62, P + 0.95), (-45.0, s * 1.62, WAY + 0.95)], 0.025, STEEL, seg=5)
        a.tube([(-48.6, s * 1.62, LOW + 0.95), (-42.3, s * 1.62, P + 0.95)], 0.025, STEEL, seg=5)
    # the red box where the teams come out
    for s in (-1, 1):
        a.block(-42.2, -40.6, s * 1.75, s * 1.9, P, 2.6, RED)
    a.quad([(-42.2, -1.95, 2.95), (-40.4, -1.95, 2.55), (-40.4, 1.95, 2.55), (-42.2, 1.95, 2.95)], RED, both=True)
    a.collide((1.8, 3.9, 0.1), (-41.3, 0, 2.75))
    for x, y in ((-46.5, 0),):
        a.lamp(x, y, 2.5, 14, 7, False)


def shell(a):
    """Ground floor, walkway, gallery, outer walls."""
    x0, x1 = -57.2, -42.3
    a.floor(x0 - 0.2, -41.9, -END, END, P, DECK, [(-48.6, -42.3, -1.7, 1.7), (-56.95, -55.45, 17.5, 23.6)])
    a.floor(-45.0, -41.95, -43.6, 43.6, WAY, CONC)
    a.floor(-50.5, -45.0, -END, END, WAY - 0.02, CONC, [(-50.5, -45.0, -1.72, 1.72)])
    a.block(x0, -50.4, -END, END, 3.6, 3.9, PLASTER)
    for s in (-1, 1):
        a.block(-50.5, -50.35, s * 1.8, s * END, 2.8, 3.7, PLASTER, False)
    a.block(TOPX - 3.1, TOPX, -END, END, TOP - 0.35, TOP, CONC)
    a.rail((-42.05, -43.55), (-42.05, 43.55), WAY, 1.05)
    # towards the pitch: a glazed front with maroon frames between concrete columns
    holes, n = [], 12
    for k in range(n):
        s0, s1 = k * 83.0 / n + 0.45, (k + 1) * 83.0 / n - 0.45
        if k == 5:
            s1 = 39.4
        if k == 6:
            s0 = 43.6
        holes.append((s0, s1, 0.5, 2.5, 'clear'))
    holes.append((41.5 - 1.6, 41.5 + 1.6, P, 2.5, 'open'))
    red_wall(a, (-42.3, -END), (-42.3, END), 0, WAY - 0.2, CONC, holes, back=PLASTER)
    # towards the square: doors and windows, white wall with louvres above
    holes = [(40.0, 43.0, P, 2.6, 'open')]
    for k in range(6):
        for s in (-1, 1):
            c = 41.5 + s * (6.85 + 6.83 * k)
            if c - 2.4 > 0.2 and c + 2.4 < 82.8:
                holes.append((c - 2.2, c + 2.2, 0.4 if k % 2 else P, 2.7, 'dark' if s < 0 and k % 2 else 'clear'))
    red_wall(a, (x0, END), (x0, -END), 0, 3.7, 'M_Plaster_White', holes, back=PLASTER)
    prof = [(-57.35, 3.6), (-57.9, 7.0), (-58.45, TOP), (-58.45, 13.9)]
    for (ax, az), (bx, bz) in zip(prof, prof[1:]):
        a.quad([(ax, -END, az), (bx, -END, bz), (bx, END, bz), (ax, END, az)], 'M_Plaster_White')
        a.quad([(ax + 0.12, -END, az), (ax + 0.12, END, az), (bx + 0.12, END, bz), (bx + 0.12, -END, bz)], RED if az > 11 else PLASTER)
    a.collide((0.3, 2 * END, 2.6), (-58.4, 0, TOP + 1.3))
    for k in range(5):
        for s in (-1, 1):
            c = s * (6.85 + 6.83 * k)
            for t in (-2.1, -0.7, 0.7, 2.1):
                a.box((0.1, 0.95, 0.95), (-57.72, c + t, 5.35), RED).box((0.12, 0.75, 0.75), (-57.75, c + t, 5.35), DARK)
    for k in range(9):
        z = 4.1 + 1.13 * k
        a.box((0.5, 2 * END - 0.4, 0.09), (back(z) + 0.1, 0, z), RED, rot=(0, -20, 0))
        a.box((0.08, 2 * END - 0.4, 0.3), (back(z) - 0.12, 0, z + 0.05), RED)
    # the panel with the name, on the south end of the west side
    y0, y1 = FRAMES[5] + 0.2, FRAMES[4] - 0.2
    b, t = (back(3.7) - 0.62, 3.7), (back(12.4) - 0.68, 12.4)
    a.quad([(b[0], y1, b[1]), (b[0], y0, b[1]), (t[0], y0, t[1]), (t[0], y1, t[1])], RED, both=True)
    lean = (t[0] - b[0], 0, t[1] - b[1])
    for size, body, z in ((0.62, 'STADIO', 5.7), (0.62, 'FILADELFIA', 4.9), (1.5, '1926', 9.0)):
        x = b[0] + (t[0] - b[0]) * (z - b[1]) / (t[1] - b[1]) - 0.05
        letters(a, body, size, (x, (y0 + y1) / 2, z), (0, -1, 0), lean, PAINT)
    # ends: maroon panels, concrete edge along the stairs, the outer stair between two red walls
    for s in (-1, 1):
        low = [(x0 - 0.2, 0), (-42.2, 0), (-42.2, WAY - 0.2), (x0 - 0.2, WAY - 0.2)]
        high = [(x0 - 0.15, WAY - 0.2), (ROW0 + 0.2, WAY - 0.2), (ROW0 + 0.2, WAY + 0.9), (TOPX + 0.2, TOP + 1.0), (-58.45, TOP + 1.0), (-57.9, 7.0)]
        for outline in (low, high):
            a.prism(outline, 0.3, RED, axis='y', at=(0, s * (END - 0.05), 0))
            a.collide_hull([(x, s * (END - 0.05) + t, z) for x, z in outline for t in (-0.15, 0.15)])
        a.beam((ROW0 + 0.2, s * (END - 0.05), WAY + 1.0), (TOPX, s * (END - 0.05), TOP + 1.1), 0.42, 0.9, CONC)
        a.flight(-53.5, -47.5, *sorted((s * 41.75, s * 43.4)), P, WAY, 20, 'x', CONC)
        a.block(-47.5, -45.0, s * 41.4, s * 43.6, WAY - 0.2, WAY, CONC)
        a.block(-53.8, -41.95, s * 43.4, s * 43.6, 0, WAY + 1.05, RED)
        a.block(-42.1, -41.95, s * 41.5, s * 43.5, 0, WAY - 0.2, RED)
        a.block(-53.6, -53.2, s * 43.4, s * 43.9, 0, 5.4, RED)
        a.tube([(-53.5, s * 43.3, P + 0.95), (-47.5, s * 43.3, WAY + 0.95)], 0.025, STEEL, seg=5)
    # room of the press on the gallery
    for s in (-1, 1):
        a.wall((-58.3, s * 3.4), (TOPX - 0.05, s * 3.4), TOP, 13.9, RED, [(0.9, 2.1, TOP, TOP + 2.1, 'open')], t=0.12)
    a.block(TOPX - 0.15, TOPX - 0.03, -3.4, 3.4, TOP, TOP + 1.0, RED)
    a.collide((0.1, 6.8, 1.3), (TOPX - 0.1, 0, TOP + 1.65))
    for k in range(7):
        a.box((0.08, 0.08, 1.4), (TOPX - 0.1, -3.4 + 1.133 * k, TOP + 1.7), RED)
    a.block(-58.4, TOPX + 0.15, -3.5, 3.5, 13.75, 13.9, RED)
    a.block(TOPX - 0.75, TOPX - 0.2, -3.1, 3.1, TOP + 0.72, TOP + 0.78, TIMBER)
    for k in range(6):
        a.box((0.42, 0.42, 0.06), (TOPX - 1.15, -2.6 + 1.04 * k, TOP + 0.46), STEEL).cyl(0.03, 0.44, (TOPX - 1.15, -2.6 + 1.04 * k, TOP + 0.22), STEEL, seg=6)
    a.lamp(-57, 0, 13.7, 18, 8)
    for y in (-30, -12, 12, 30):
        a.lamp(-57.3, y, 13.8, 22, 11)
    a.rail((TOPX - 0.05, -31.0), (TOPX - 0.05, -18.9), TOP, 1.0)
    a.rail((TOPX - 0.05, 18.9), (TOPX - 0.05, 31.0), TOP, 1.0)
    for s in (-1, 1):
        a.rail((TOPX - 0.05, s * 32.5), (TOPX - 0.05, s * 41.2), TOP, 1.0)
        a.rail((TOPX - 0.05, s * 4.9), (TOPX - 0.05, s * 17.5), TOP, 1.0)


def roof(a):
    for y in FRAMES:
        for (ax, az, aw), (bx, bz, bw) in zip(PATH, PATH[1:]):
            d = math.hypot(bx - ax, bz - az)
            nx, nz = (bz - az) / d, -(bx - ax) / d
            p = [(ax + nx * aw / 2, az + nz * aw / 2), (bx + nx * bw / 2, bz + nz * bw / 2), (bx - nx * bw / 2, bz - nz * bw / 2), (ax - nx * aw / 2, az - nz * aw / 2)]
            for w, q in ((0.12, p), (0.42, [p[0], p[1], (p[1][0] - nx * 0.06, p[1][1] - nz * 0.06), (p[0][0] - nx * 0.06, p[0][1] - nz * 0.06)]),
                         (0.42, [(p[3][0] + nx * 0.06, p[3][1] + nz * 0.06), (p[2][0] + nx * 0.06, p[2][1] + nz * 0.06), p[2], p[3]])):
                a.prism(q, w, STEEL, axis='y', at=(0, y, 0))
        a.collide_hull([(x + s, y + t, z) for (x, z) in ((PATH[0][0], 0), (PATH[2][0], PATH[2][1])) for s in (-0.55, 0.55) for t in (-0.2, 0.2)])
        a.block(-58.7, -57.1, y - 0.4, y + 0.4, 0, 0.3, CONC, False)
    (x0, z0, _w), (x1, z1, _v) = PATH[5], PATH[7]
    x0, z0, x1, z1 = x0 - 0.4, z0 + 0.62, x1 + 0.7, z1 + 0.5
    for i in range(10):
        t = (i + 0.3) / 9.6
        a.box((0.16, 2 * END + 0.6, 0.22), (x0 + (x1 - x0) * t, 0, z0 + (z1 - z0) * t - 0.14), RED)
    a.quad([(x0, -END - 0.4, z0), (x1, -END - 0.4, z1), (x1, END + 0.4, z1), (x0, END + 0.4, z0)], RED)
    a.quad([(x0, -END - 0.4, z0 - 0.02), (x0, END + 0.4, z0 - 0.02), (x1, END + 0.4, z1 - 0.02), (x1, -END - 0.4, z1 - 0.02)], RED)
    for y in (-END - 0.4, END + 0.4):
        a.beam((x0, y, z0 + 0.06), (x1, y, z1 + 0.06), 0.1, 0.34, STEEL)
    # truss along the front edge with the floodlights
    zc, m = z1 - 0.25, 36
    for dx, dz in ((0.1, 0), (0.1, -1.1), (-0.75, -0.2), (-0.75, -1.1)):
        a.box((0.09, 2 * END + 0.4, 0.09), (x1 + dx - 0.2, 0, zc + dz), STEEL)
    for k in range(m):
        ya, yb = -END + 2 * END * k / m, -END + 2 * END * (k + 1) / m
        up = k % 2
        a.tube([(x1 - 0.1, ya, zc - 1.1 * up), (x1 - 0.1, yb, zc - 1.1 * (1 - up))], 0.03, STEEL, seg=4)
        a.box((0.85, 0.05, 0.05), (x1 - 0.52, ya, zc - 1.1), STEEL).box((0.05, 0.05, 1.1), (x1 - 0.1, ya, zc - 0.55), STEEL)
        if k % 3 == 1:
            a.box((0.35, 0.75, 0.6), (x1 + 0.1, ya, zc - 0.75), 'M_Paint_Black', rot=(0, 35, 0))
            a.box((0.03, 0.62, 0.48), (x1 + 0.26, ya, zc - 0.84), BULB, rot=(0, 35, 0))


def cubby(a, x, y, z, d, width=0.8, mat=RED):
    """A place in a changing room against a wall; d: (dx, dy) into the room."""
    dx, dy = d

    def bl(u0, u1, v0, v1, z0, z1, m, hard=False):
        xs = [x + dx * v - dy * u for u in (u0, u1) for v in (v0, v1)]
        ys = [y + dy * v + dx * u for u in (u0, u1) for v in (v0, v1)]
        a.block(min(xs), max(xs), min(ys), max(ys), z + z0, z + z1, m, hard)
    w = width / 2
    bl(-w, w, 0, 0.04, 0, 2.05, mat)
    bl(-w, w, 0, 0.62, 0.4, 0.46, TIMBER)
    bl(-w, w, 0.03, 0.5, 1.75, 1.8, mat)
    bl(w - 0.03, w, 0.03, 0.55, 0, 2.05, mat)
    bl(-w + 0.06, w - 0.06, 0.06, 0.16, 0.55, 1.2, PAINT if mat == RED else SEAT)  # a shirt on its hook
    bl(-w, w, 0, 0.6, 0, 2.0, None, True)


def changing(a, x0, x1, y0, y1, wet, mat=RED):
    """Places along three walls (the one at y = wet has the door of the showers), a table in the middle, lamps."""
    z = LOW
    for k in range(int((x1 - x0 - 0.8) / 0.82)):
        x = x0 + 1.3 + 0.82 * k
        if x < x1 - 0.6:
            for y, s in ((y0, 1), (y1, -1)):
                if y != wet or x > x0 + 3.0:
                    cubby(a, x, y + 0.08 * s, z, (0, s), mat=mat)
    n = int((y1 - y0 - 1.6) / 0.82)
    for k in range(n):
        cubby(a, x1 - 0.08, (y0 + y1) / 2 + (k - (n - 1) / 2) * 0.82, z, (-1, 0), mat=mat)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a.block(cx - 1.3, cx + 1.3, cy - 0.6, cy + 0.6, z + 0.86, z + 0.92, PAINT, False)
    a.block(cx - 1.1, cx + 1.1, cy - 0.45, cy + 0.45, z, z + 0.86, STEEL)
    for x in (cx - 3, cx + 3):
        a.lamp(x, cy, -0.25, 22, 9)


def basement(a):
    z0, z1 = LOW, -0.15
    x0, x1, xc = PIT[0] + 0.15, -42.0, -54.2
    a.floor(PIT[0], x1 + 0.1, -END + 0.1, END - 0.1, z0, 'M_Floor_Resin')
    white = dict(low=(1.1, RED), t=0.2)
    for p, q in (((x0, -41.3), (x0, 41.3)), ((x1, 41.3), (x1, 1.7)), ((x1, -1.7), (x1, -41.3)), ((x0, 41.3), (x1, 41.3)), ((x1, -41.3), (x0, -41.3))):
        a.wall(p, q, z0, z1, PLASTER, **white)

    def door(y):
        return (y - 0.6, y + 0.6, z0, z0 + 2.15, 'open')
    # the corridor and its doors; rooms: (y0, y1, name)
    rooms = [(-38.5, -31.0, 'STAFF'), (-31.0, -25.6, 'ARBITRI'), (-25.6, -14.6, 'OSPITI'), (-14.6, -1.85, 'PRIMAVERA'),
             (1.85, 15.6, 'PRIMA SQUADRA'), (15.6, 24.8, 'MASSAGGI'), (24.8, 38.5, 'PISCINE E RECUPERO')]
    doors = [door((r[0] + r[1]) / 2 + 38.5) for r in rooms] + [(38.5 - 1.7, 38.5 + 1.7, z0, z0 + 2.6, 'open')]
    a.wall((xc, -38.5), (xc, 38.5), z0, z1, PLASTER, doors, **white)
    for y in sorted({v for r in rooms for v in r[:2]}):
        a.wall((xc, y), (x1, y) if abs(y) > 2 else (-50.4, y), z0, z1, PLASTER, t=0.2)
    for y0, y1, name in rooms:
        letters(a, name, 0.24, (xc - 0.12, (y0 + y1) / 2, z0 + 2.4), (0, -1, 0), (0, 0, 1), RED)
    # changing rooms with their showers at the far end
    for y0, y1, mat in ((-14.5, -2.0, RED), (-25.5, -14.7, 'M_Paint_Blue'), (2.0, 15.5, RED)):
        ys = y1 - 3.0 if y0 > 0 else y0 + 3.0
        a.wall((xc + 0.1, ys), (x1, ys), z0, z1, 'M_Tiles_White', [(1.0, 2.2, z0, z0 + 2.15, 'open')], t=0.15)
        changing(a, xc, x1, *((y0, ys) if y0 > 0 else (ys, y1)), wet=ys, mat=mat)
        a.showers(-51.0, x1 - 0.4, (y1 - 0.05) if y0 > 0 else (y0 + 0.05), z0, -1 if y0 > 0 else 1, 8)
        a.lamp(-48, (ys + (y1 if y0 > 0 else y0)) / 2, -0.25, 18, 8)
    for k in range(5):
        cubby(a, xc + 1.4 + 0.82 * k, -30.9, z0, (0, 1), mat='M_Paint_Black')
    a.block(-46.5, -45.2, -29.5, -28.0, z0, z0 + 0.75, TIMBER)
    for k in range(3):  # massage beds
        x = -51.5 + 3.4 * k
        a.block(x - 0.35, x + 0.35, 19.4, 21.4, z0 + 0.65, z0 + 0.75, SEAT)
        a.block(x - 0.25, x + 0.25, 19.7, 21.1, z0, z0 + 0.65, STEEL, False)
    a.lockers(-52.8, -43.0, 24.2, 24.65, z0, 'y-')
    for cx, cy in ((-50.6, 31.6), (-45.4, 31.6)):  # tubs of warm and cold water
        a.block(cx - 1.5, cx + 1.5, cy - 2.2, cy + 2.2, z0, z0 + 0.7, 'M_Tiles_Blue')
        a.quad([(cx - 1.25, cy - 1.95, z0 + 0.71), (cx + 1.25, cy - 1.95, z0 + 0.71), (cx + 1.25, cy + 1.95, z0 + 0.71), (cx - 1.25, cy + 1.95, z0 + 0.71)], 'M_Water_Pool')
    a.block(-51.5, -46.0, -35.6, -34.4, z0 + 0.72, z0 + 0.78, TIMBER)  # table of the coaches, board
    a.block(-51.0, -46.5, -35.3, -34.7, z0, z0 + 0.72, STEEL, False)
    a.box((0.05, 3.4, 1.5), (x1 - 0.15, -34.8, z0 + 1.6), PAINT).box((0.06, 0.02, 1.5), (x1 - 0.17, -34.8, z0 + 1.6), RED)
    for x, y in ((-47, -34.8), (-47, -28.3), (-48, 20), (-48, 31.6)):
        a.lamp(x, y, -0.25, 20, 9)
    for y in (-34, -20, -7, 0, 8, 27, 36):
        a.lamp(-55.7 if abs(y) > 1 else -53.0, y, -0.25, 14, 8)
    letters(a, 'FORZA VECCHIO CUORE GRANATA', 0.42, (x0 + 0.13, 0, z0 + 1.9), (0, 1, 0), (0, 0, 1), RED)
    # the stair from the ground floor
    a.flight(-56.95, -55.45, 23.6, 17.5, LOW, P, 21, 'y', CONC)
    a.tube([(-55.4, 23.6, LOW + 0.95), (-55.4, 17.5, P + 0.95)], 0.025, STEEL, seg=5)


def rooms(a):
    """Ground floor: hall in the middle, gym to the north, press room, canteen and store to the south."""
    x0, x1, z1 = -57.0, -42.5, 3.6

    def cross(y, mat=PLASTER, d=1.4):
        a.wall((x0, y), (-50.4, y), P, z1, mat, [(d, d + 1.5, P, P + 2.15, 'open')], t=0.15)
        a.wall((-50.4, y), (x1, y), P, WAY - 0.2, mat, t=0.15)
    cross(3.43)
    cross(-3.43)
    cross(-17.1)
    cross(-30.7)
    # hall
    a.block(-54.0, -53.2, -3.3, -1.9, P, P + 1.05, RED)
    letters(a, 'STADIO FILADELFIA', 0.34, (-50.55, 0, 3.25), (0, -1, 0), (0, 0, 1), PAINT)
    a.block(-50.6, -50.5, -1.9, 1.9, 2.95, 3.6, RED, False)
    for s in (-1, 1):
        a.block(-50.5, -50.35, s * 1.85, s * 3.35, P, 2.8, PLASTER)
        a.bench(-52.9, -51.2, s * 3.0 - 0.18, s * 3.0 + 0.18, P)
    a.lamp(-54, 0, z1, 26, 10)
    # stair down
    a.rail((-57.0, 23.66), (-55.45, 23.66), P)
    a.rail((-55.42, 17.5), (-55.42, 23.6), P)
    # gym: black floor, mirrors, racks, treadmills towards the pitch
    a.box((13.0, 16.4, 0.02), (-48.9, 32.6, P + 0.01), 'M_Rubber_Black')
    for k in range(7):
        y = 6.0 + 2.6 * k
        a.block(-45.6, -43.7, y - 0.42, y + 0.42, P, P + 0.2, 'M_Paint_Black')
        a.box((0.08, 0.8, 0.1), (-43.7, y, P + 1.25), 'M_Paint_Black').box((0.06, 0.5, 0.35), (-43.62, y, P + 1.45), DARK)
        for s in (-0.38, 0.38):
            a.tube([(-43.8, y + s, P + 0.2), (-43.7, y + s, P + 1.25), (-44.5, y + s, P + 1.05)], 0.03, STEEL, seg=5)
        a.collide((1.9, 0.9, 1.3), (-44.65, y, P + 0.65))
    for k in range(4):
        y = 27.0 + 3.6 * k
        a.block(-48.4, -47.9, y - 0.9, y + 0.9, P + 0.4, P + 0.5, SEAT)  # bench press
        for s in (-0.55, 0.55):
            a.box((0.07, 0.07, 1.15), (-48.2 + s, y + 0.75, P + 0.57), STEEL)
        a.cyl(0.016, 2.0, (-48.2, y + 0.75, P + 1.18), STEEL, axis='x', seg=6)
        for s in (-0.85, 0.85):
            a.cyl(0.22, 0.12, (-48.2 + s, y + 0.75, P + 1.18), 'M_Rubber_Black', axis='x', seg=12)
        a.block(-44.4, -43.2, y - 0.6, y + 0.6, P, P + 2.1, None)
        for s in (-0.55, 0.55):
            for t in (-0.55, 0.55):
                a.box((0.08, 0.08, 2.1), (-43.8 + s, y + t, P + 1.05), RED)
        a.box((0.5, 1.1, 0.9), (-43.8, y, P + 0.6), 'M_Paint_Black')
    for k in range(6):
        a.box((0.03, 2.4, 1.9), (x0 + 0.03, 26.6 + 2.45 * k, P + 1.25), 'M_Paint_Silver')
    a.block(-56.9, -56.4, 6.0, 14.0, P, P + 0.9, 'M_Paint_Black')
    for k in range(14):
        a.cyl(0.09, 0.3, (-56.65, 6.3 + 0.56 * k, P + 1.0), 'M_Rubber_Black', axis='x', seg=8)
    for y in (8, 15, 24, 31, 38):
        a.lamp(-48.0, y, 2.82, 26, 11)
    # press room: table with microphones in front of a panel without sponsors, chairs
    a.block(-44.6, -43.9, -13.2, -7.2, P + 0.72, P + 0.78, RED)
    a.block(-44.1, -44.0, -13.2, -7.2, P, P + 0.72, RED)
    a.block(-43.0, -42.9, -14.2, -6.2, P, 2.6, RED)
    letters(a, 'SALA STAMPA', 0.5, (-43.05, -10.2, P + 2.0), (0, -1, 0), (0, 0, 1), PAINT)
    for k in range(4):
        y = -12.4 + 1.45 * k
        a.box((0.45, 0.45, 0.06), (-43.45, y, P + 0.46), 'M_Paint_Black').box((0.06, 0.45, 0.5), (-43.25, y, P + 0.75), 'M_Paint_Black')
        a.tube([(-44.3, y, P + 0.78), (-44.35, y, P + 1.0), (-44.2, y, P + 1.08)], 0.012, 'M_Paint_Black', seg=5)
    for i in range(6):
        for k in range(10):
            x, y = -46.6 - 1.05 * i, -14.8 + 1.02 * k
            a.box((0.42, 0.44, 0.05), (x, y, P + 0.45), SEAT).box((0.05, 0.44, 0.42), (x - 0.22, y, P + 0.72), SEAT).box((0.34, 0.36, 0.42), (x, y, P + 0.21), STEEL)
        a.collide((0.5, 9.8, 0.9), (-46.65 - 1.05 * i, -10.2, P + 0.45))
    for x, y in ((-48, -10.2), (-54, -10.2)):
        a.lamp(x, y, 2.82 if x > -50 else z1, 28, 10)
    # canteen
    a.counter(-53.4, -50.8, -29.9, -29.2, P)
    for i in range(3):
        for k in range(3):
            x, y = -46.0 - 2.7 * i, -20.0 - 3.2 * k
            a.box((1.3, 0.8, 0.05), (x, y, P + 0.74), TIMBER).cyl(0.04, 0.72, (x, y, P + 0.36), STEEL, seg=8)
            for s in (-0.4, 0.4):
                for t in (-0.75, 0.75):
                    a.box((0.4, 0.4, 0.05), (x + s, y + t, P + 0.45), SEAT).box((0.3, 0.3, 0.43), (x + s, y + t, P + 0.22), STEEL)
            a.collide((1.4, 1.9, 0.75), (x, y, P + 0.37))
    # store of the kit: shelves, balls, a mower
    for y in (-33.2, -36.0, -38.8):
        a.block(-49.5, -43.5, y - 0.25, y + 0.25, P, P + 1.9, None)
        for z in (0.1, 0.7, 1.3, 1.9):
            a.box((6.0, 0.5, 0.04), (-46.5, y, P + z), STEEL)
        for x in (-49.4, -46.5, -43.6):
            a.box((0.05, 0.5, 1.9), (x, y, P + 0.95), STEEL)
        for z in (0.1, 0.7, 1.3):
            for k in range(11):
                m = (PAINT, SEAT, 'M_Cloth_Navy')[(k * 7 + int(z * 10)) % 3]
                if k % 4 == 1:
                    a.lathe([(0.0, 0.0), (0.09, 0.04), (0.125, 0.12), (0.09, 0.21), (0.0, 0.24)], (-49.0 + 0.5 * k, y, P + z + 0.02), PAINT, seg=8)
                else:
                    a.box((0.4, 0.36, 0.26), (-49.0 + 0.5 * k, y, P + z + 0.15), m)
    for y in (-20.5, -27, -36):
        a.lamp(-48.5, y, 2.82, 24, 10)
        a.lamp(-54.0, y, z1, 20, 9)


def ways():
    r, tall = 0.3, 1.8
    slope = RISE / TREAD

    def aisle(c):
        return [(-43.4, c), (ROW0 + 0.4, c), (TOPX - 0.9, c)]
    return {
        'street, gate, square, hall': (r, tall, 0.0, [(-67.5, -72), (-67.5, -40), (-64, 0), (-58.4, 0), (-53.6, 0), (-51.6, 0)]),
        'public stair, walkway': (r, tall, P, [(-53.6, 0), (-50.8, 0), (-44.6, 0), (-43.4, 0), (-43.4, 40), (-43.4, 0), (-43.4, -40)]),
        **{'stand, stair %g' % c: (r, tall, WAY, aisle(c)) for c in AISLES},
        'gallery, press box': (r, tall, TOP, [(-56.6, 31.8), (-56.6, 40), (-56.6, 8), (-56.6, -8), (-56.6, -40)]),
        'outer stairs, south': (r, tall, P, [(-62, -46), (-55, -44.2), (-54.4, -42.55), (-46.0, -42.5), (-43.4, -42.4), (-43.4, -38)]),
        'outer stairs, north': (r, tall, P, [(-62, 46), (-55, 44.2), (-54.4, 42.55), (-46.0, 42.5), (-43.4, 42.4), (-43.4, 38)]),
        'gym, down to the changing rooms': (r, tall, P, [(-54.8, 0), (-54.9, 2.6), (-54.9, 4.4), (-53.5, 6), (-53.5, 15), (-56.2, 16.2), (-56.2, 23.9), (-56.2, 25), (-54.9, 25.4), (-54.9, 14)]),
        'gym to its end': (r, tall, P, [(-53.5, 15), (-54.3, 18), (-53.5, 26), (-52, 40)]),
        'corridor, tunnel, pitch': (r, tall, LOW, [(-55.7, 37.5), (-55.7, 25.4), (-54.9, 23.0), (-54.9, 17), (-55.7, 14), (-55.7, 0), (-52, 0), (-48.8, 0), (-42.0, 0), (-39.6, 0), (-38, 0), (0, 0)]),
        'corridor south': (r, tall, LOW, [(-55.7, 0), (-55.7, -38)]),
        'first team, showers': (r, tall, LOW, [(-55.7, 8.7), (-52.5, 8.7), (-52.5, 11.4), (-52.5, 13.6), (-45, 13.7)]),
        'youth team, showers': (r, tall, LOW, [(-55.7, -8.2), (-52.5, -8.2), (-52.5, -10.4), (-52.5, -12.4), (-45, -12.8)]),
        'visitors, showers': (r, tall, LOW, [(-55.7, -20.1), (-52.5, -20.1), (-52.5, -21.6), (-52.5, -23.6), (-45, -23.8)]),
        'referees': (r, tall, LOW, [(-55.7, -28.3), (-47.2, -28.3)]),
        'staff': (r, tall, LOW, [(-55.7, -34.75), (-53, -34.75), (-53, -33), (-44, -33)]),
        'massage': (r, tall, LOW, [(-54.9, 20.2), (-53, 20.2), (-53, 22.4), (-44, 22.4)]),
        'tubs': (r, tall, LOW, [(-55.7, 31.65), (-53, 31.65), (-53, 28.4), (-44, 28.4)]),
        'press room, canteen, store': (r, tall, P, [(-54.9, 0), (-54.9, -5), (-54.9, -16), (-54.9, -28.4), (-54.9, -32), (-54.9, -40), (-54.9, -34.6), (-44, -34.6)]),
        'round the pitch, east terrace': (r, tall, P, [(-38, 0), (-36.9, -30), (-36.9, -54), (36.3, -56.0), (36.6, -56.7), (43.9, -57.5), (47.4, -55), (47.4, -36), (44.2, -36), (44.2, -45.2), (42.8, -45.2), (42.8, -40), (38.3, -40)]),
        'south terrace': (r, tall, P, [(43.9, -57.5), (40, -65.2), (22, -65.2), (20.4, -63.9), (12.7, -63.9), (12.7, -62.4), (0, -62.4), (0, -58)]),
        'north terrace': (r, tall, P, [(-36.9, 30), (-36.9, 54), (36.3, 56.0), (36.6, 56.7), (43.9, 57.5), (40, 65.2), (22, 65.2), (20.4, 63.9), (12.7, 63.9), (12.7, 62.4), (0, 62.4), (0, 58)]),
        'corner gates': (r, tall, P, [(44, -57.5), (46, -65), (46, -72)]),
        'second pitch, its stand': (r, tall, P, [(-67.5, 2), (-70, 2), (-72.6, 2), (-74.8, 2), (-78.5, 2), (-112, 2)]),
        'north gate': (r, tall, P, [(-64, 0), (-68, 60), (-68, 72)]),
        'south of the stand to the pitch': (r, tall, P, [(-62, -46), (-50, -47.6), (-40.4, -47.6), (-36.9, -47)]),
    }


VIEWS = {  # target, eye, lens
    'Pitch': ((-50, 0, 7), (6, -44, 1.8), 22),
    'Front': ((-50, 0, 7), (20, 0, 2.2), 20),
    'Square': ((-63, -20, 6), (-69, -58, 1.8), 17),
    'Street': ((-62, -40, 4), (-70, -86, 9), 22),
    'Above': ((-45, 0, 0), (60, -130, 95), 28),
    'Seats': ((-42, 30, 5), (-56.5, -30, 13.2), 18),
    'Old_Curve': ((-47, -59, 3), (-62, -80, 4), 24),
    'Changing': ((-42, 8, -2.4), (-53.6, 3.0, -1.9), 15),
    'Tunnel': ((-41, 0, 1), (-52.6, 0.4, -2.0), 18),
    'Gym': ((-46, 34, 1), (-56, 4.5, 1.9), 16),
    'Press': ((-43, -10, 1.3), (-56.4, -5, 1.9), 16),
    'Terrace': ((40, 0, 2), (18, -40, 1.8), 22),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    a, b = Place(SITE, 'Landmarks', 90000), Place(STAND, 'Landmarks', 120000)
    ground(a)
    terraces(a)
    old_curve(a, -1)
    old_curve(a, 1)
    memory(a)
    around(a)
    shell(b)
    rows(b)
    seats(b)
    middle(b)
    roof(b)
    basement(b)
    rooms(b)
    ring = [(-149.5, 68.5), (49.5, 68.5), (49.5, -67.1), (-98.3, -67.1), (-98.3, -47.9), (-149.5, -47.9)]
    stand = [(-58.4, -44.0), (-40, -44.0), (-40, 44.0), (-58.4, 44.0)]

    def put():
        b.export()
        place(SITE, FRAME, world, 'Filadelfia', [], ring, ring, a.lamps)
        place(STAND, FRAME, world, None, [], None, stand, b.lamps)
        path = nt.ART / 'placements.json'
        d = json.loads(path.read_text(encoding='utf-8'))
        here = d['landmarks'][SITE]
        here.pop('replacesLandmarks')
        here['replaces'] = [[round(v, 1) for v in world(-50.5, 1.3)]]  # the grandstand of OpenStreetMap
        path.write_text(json.dumps(d, indent=2) + '\n', encoding='utf-8')
        nt.write_qa('A7_Filadelfia_Stand', [b])
    print('  ', b.name, sum(len(f.verts) - 2 for f in b.bm.faces), 'triangles,', len(b.ucx), 'collision shapes,', len(b.lamps), 'lamps')
    both(args, a, b, put)


def both(args, a, b, put):
    """run() of pool_parts checks one asset; here the ways cross two."""
    check = pp.pala.check_routes
    pp.pala.check_routes = lambda assets: check([*assets, b])
    placed = a.place
    a.place = lambda: (placed(), b.place())
    keep, a.lamps = a.lamps, a.lamps + b.lamps
    outside = [(-160, 60, -100, -67.0), (-160, 60, 68.4, 100)]
    run(args, a, ways(), outside, VIEWS, 'Filadelfia', lambda: (setattr(a, 'lamps', keep), put()), below=-6)


if __name__ == '__main__':
    main()
