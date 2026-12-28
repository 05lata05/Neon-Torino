"""Parts of the School of Management and Economics (art/tools/build_sme.py): walls with openings, stairs, vaults, roofs,
rows of seats. Nothing here is a place: sizes and positions are in build_sme.py.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)
import bmesh  # noqa: E402
from mathutils.geometry import tessellate_polygon  # noqa: E402

from build_circolo_stampa import bar, face, flat, span  # noqa: E402
from nt_art import Vector  # noqa: E402

BRICK, RUBBLE, STONE, TILES = 'M_Brick_Turin', 'M_Stone_Rubble', 'M_Stone_Light', 'M_RoofTiles_Coppi'
PLASTER, CREAM, WHITE = 'M_Plaster_White', 'M_Plaster_Cream', 'M_Paint_White'
GLASS, WOOD, GREY, BLACK, DARK = 'M_Glass_Dark', 'M_Wood_Bench', 'M_Metal_Grey', 'M_Metal_Black', 'M_Panel_Dark'
RESIN, LIGHT, PLY, LUSERNA = 'M_Floor_Resin', 'M_Light_White', 'M_Plywood_Orange', 'M_Luserna_Stone'


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def solid(a, x, y, z):
    """Collision only."""
    span(a, x, y, z, None, True)


def upright(a, pts, z0, z1):
    a.collide_hull([(*p, z) for p in pts for z in (z0, z1)])


def patch(a, outer, holes, put, out, mat):
    """Flat surface with holes; put: 2D point -> 3D."""
    pts = [p for r in [outer, *holes] for p in r]
    for t in tessellate_polygon([[Vector((*p, 0)) for p in r] for r in [outer, *holes]]):
        q = [put(*pts[i]) for i in t]
        if (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[1])).length > 1e-7:
            face(a, q, out, mat)


def floor(a, ring, holes, z, mat, thick=0.3, under=PLASTER):
    """A floor slab with holes: top, underside, edges of the holes. Collision apart."""
    patch(a, ring, holes, lambda x, y: (x, y, z), (0, 0, 1), mat)
    if under:
        patch(a, ring, holes, lambda x, y: (x, y, z - thick), (0, 0, -1), under)
        for h in holes:
            mx, my = sum(p[0] for p in h) / len(h), sum(p[1] for p in h) / len(h)
            for p, q in zip(h, h[1:] + h[:1]):
                look = (mx - (p[0] + q[0]) / 2, my - (p[1] + q[1]) / 2, 0)
                face(a, [(*p, z - thick), (*q, z - thick), (*q, z), (*p, z)], look, under)


# ---- walls ----

def hole(c, w, b, e, kind='open', arch=0.0, nx=2, bars=()):
    """An opening centred at c, w wide, from b to e. kind: 'open' (frame, one sees through), 'dark' (glass, nothing behind),
    'door' (open doorway with a frame), 'gap' (bare opening one walks through), 'leaf' (closed door).
    arch: height of the curved top; bars: heights of the rails between b and e, as fractions."""
    return dict(c=c, w=w, b=b, e=e, kind=kind, arch=arch, nx=nx, bars=bars)


def contour(h, b=None, n=8):
    s0, s1, b, r = h['c'] - h['w'] / 2, h['c'] + h['w'] / 2, h['b'] if b is None else b, h['arch']
    if not r:
        return [(s0, b), (s1, b), (s1, h['e']), (s0, h['e'])]
    top = [(h['c'] + h['w'] / 2 * math.cos(math.pi * i / n), h['e'] - r + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return [(s0, b), (s1, b), *top]


def wall(a, p, q, z0, z1, holes=(), out=BRICK, inner=None, t=0.45, solid=True, skirt=None, low=None, caps=True):
    """Wall from p to q; its outer face is on the line, on the right hand; t thick inwards. skirt: material of a 30 cm
    skirting on the inner side (and outer, if both faces are plaster). caps: close the two ends."""
    d = math.dist(p, q)
    u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    n = (u[1], -u[0])

    def at(s, z, o=0.0):
        return p[0] + u[0] * s + n[0] * o, p[1] + u[1] * s + n[1] * o, z

    def board(s0, s1, b, e, o, w, mat, hard=False):
        bar(a, at(s0, 0, o)[:2], at(s1, 0, o)[:2], b, e, w, mat, hard)
    # openings one above the other share a stretch of wall
    groups = []
    for h in sorted(holes, key=lambda h: h['c'] - h['w'] / 2):
        if groups and h['c'] - h['w'] / 2 < groups[-1][1] + 0.05:
            groups[-1][0].append(h)
            groups[-1][1] = max(groups[-1][1], h['c'] + h['w'] / 2)
        else:
            groups.append([[h], h['c'] + h['w'] / 2, h['c'] - h['w'] / 2])
    cuts = [0.0] + [(g[1] + k[2]) / 2 for g, k in zip(groups, groups[1:])] + [d]
    for i in range(len(cuts) - 1):
        s0, s1 = cuts[i], cuts[i + 1]
        outline, inside = [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], []
        for h in groups[i][0] if groups else ():
            if h['kind'] == 'leaf':
                continue
            if h['b'] <= z0 + 1e-4:
                c = contour(h, z0)
                outline = [(s0, z0), c[0], *c[:1:-1], c[1], (s1, z0), (s1, z1), (s0, z1)]
            else:
                inside.append(contour(h))
        patch(a, outline, inside, lambda s, z: at(s, z), (*n, 0), out)
        if inner:
            patch(a, outline, inside, lambda s, z: at(s, z, -t), (-n[0], -n[1], 0), inner)
    if inner and t > 0.05 and caps:
        for s, k in ((0.0, -1), (d, 1)):
            face(a, [at(s, z0), at(s, z1), at(s, z1, -t), at(s, z0, -t)], (u[0] * k, u[1] * k, 0), inner)
    for h in holes:
        kind, s0, s1, b, e = h['kind'], h['c'] - h['w'] / 2, h['c'] + h['w'] / 2, h['b'], h['e']
        if t < 0.05:
            continue  # a lining: the wall behind it has the reveals
        if kind == 'leaf':
            for o, k in ((0.0, 1), (-t, -1)) if inner else ((0.0, 1),):
                board(s0 - 0.12, s1 + 0.12, b, e + 0.12, o + 0.02 * k, 0.05, WHITE)
                board(s0, s1, b + 0.01, e, o + 0.05 * k, 0.05, WOOD)
                board(s1 - 0.2, s1 - 0.08, b + 1.0, b + 1.05, o + 0.09 * k, 0.05, GREY)
            continue
        deep = t if inner else min(t, 0.32)
        c = contour(h)
        mid = Vector(at(h['c'], (b + e) / 2, -deep / 2))
        for i, (v, w) in enumerate(zip(c, c[1:] + c[:1])):
            if i == 0 and b <= z0 + 1e-4:
                continue
            m = Vector(at((v[0] + w[0]) / 2, (v[1] + w[1]) / 2, -deep / 2))
            up = 0.004 if i == 0 and kind in ('door', 'gap', 'leaf') else 0.0  # a threshold lies just above the floor it crosses
            face(a, [at(v[0], v[1] + up), at(w[0], w[1] + up), at(w[0], w[1] + up, -deep), at(v[0], v[1] + up, -deep)], mid - m, STONE if i == 0 else (inner or out))
        if kind == 'gap':
            continue
        o = -deep * 0.6 if kind != 'dark' else -deep + 0.05
        both = kind != 'dark'
        if kind == 'dark':
            patch(a, c, [], lambda s, z, o=o: at(s, z, o - 0.03), (*n, 0), GLASS)

        def strip(s2, z2, s3, z3, w):  # a flat white bar of the frame, w wide
            dx, dz = s3 - s2, z3 - z2
            k = math.hypot(dx, dz)
            if k < 1e-4:
                return
            x, y = -dz / k * w / 2, dx / k * w / 2
            q4 = [at(s2 + x, z2 + y, o), at(s3 + x, z3 + y, o), at(s3 - x, z3 - y, o), at(s2 - x, z2 - y, o)]
            face(a, q4, (*n, 0), WHITE)
            if both:
                face(a, [(v[0] - n[0] * 0.03, v[1] - n[1] * 0.03, v[2]) for v in q4], (-n[0], -n[1], 0), WHITE)
        for i, (v, w) in enumerate(zip(c, c[1:] + c[:1])):
            if not (i == 0 and kind == 'door'):
                strip(*v, *w, 0.16)
        spring = e - h['arch']
        if kind == 'door':
            top = b + 2.45
            if e - top > 0.3:
                strip(s0, top, s1, top, 0.14)
                strip(h['c'], top, h['c'], e, 0.07)
            for s in (s0 + 0.03, s1 - 0.03):  # the leaves, open against the reveals
                w = min(h['w'] / 2, deep + 0.5) if kind == 'door' else 0
                x0, y0, _ = at(s, 0, o)
                x1, y1, _ = at(s, 0, o + w)
                for k in (0.0, w):
                    x, y, _ = at(s, 0, o + k)
                    a.box((0.05, 0.05, min(top, e) - b - 0.05), (x, y, (b + min(top, e)) / 2), WHITE)
                for z in (b + 0.12, b + 1.0, min(top, e) - 0.08):
                    bar(a, (x0, y0), (x1, y1), z - 0.05, z + 0.05, 0.045, WHITE)
        else:
            for i in range(1, h['nx']):
                s = s0 + h['w'] * i / h['nx']
                r = h['arch'] * math.sqrt(max(0, 1 - ((s - h['c']) / (h['w'] / 2)) ** 2))
                strip(s, b, s, spring + r, 0.1 if h['nx'] == 2 or i * 2 == h['nx'] else 0.06)
            for f in h['bars']:
                strip(s0, b + (e - b) * f, s1, b + (e - b) * f, 0.07)
    if skirt:
        s = 0.0
        for h in sorted((h for h in holes if h['kind'] in ('door', 'gap', 'leaf')), key=lambda h: h['c']) + [hole(d + 1, 2, 0, 0)]:
            if h['c'] - h['w'] / 2 - s > 0.1:
                for o in (-t - 0.012, 0.012) if out in (PLASTER, CREAM) else (-t - 0.012,):
                    board(s, min(d, h['c'] - h['w'] / 2), (z0 if low is None else low), (z0 if low is None else low) + 0.3, o, 0.024, skirt)
            s = h['c'] + h['w'] / 2
    if solid:
        s = 0.0
        ways = sorted((h for h in holes if h['kind'] in ('door', 'gap')), key=lambda h: h['c'])
        for h in ways:
            s0, s1 = h['c'] - h['w'] / 2, h['c'] + h['w'] / 2
            if s0 - s > 0.02:
                board(s, s0, z0, z1, -t / 2, t, None, True)
            if h['b'] - z0 > 0.02:
                board(s0, s1, z0, h['b'], -t / 2, t, None, True)
            if z1 - h['e'] > 0.02:
                board(s0, s1, h['e'], z1, -t / 2, t, None, True)
            s = s1
        if d - s > 0.02:
            board(s, d, z0, z1, -t / 2, t, None, True)


# ---- the brick fronts of 1887 ----

def order_holes(c, z, state, wide=False, arched=False, narrow=1.5):
    """Windows of one bay in one order 7.16 m high: a tall one and its upper light, or the large arched one. state: the kinds
    of the lower and of the upper opening."""
    lo, hi = state
    if wide:
        kind = 'open' if 'open' in state else 'dark'
        return [hole(c, 3.3, z + 0.9, z + 6.35, kind, 1.65, 6, (0.17, 0.34, 0.51, 0.69))]
    out = []
    if lo:
        out.append(hole(c, narrow, z + 0.9, z + 3.5, lo, 0, 2, (0.33, 0.67)))
    if hi:
        out.append(hole(c, narrow, z + 4.8, z + 6.2, hi, 0.65 if arched else 0, 2, () if arched else (0.5,)))
    return out


def dress(a, p, q, bays, z0, z1, first=False, rubble=True, brackets=False):
    """What stands out from the brick: pilasters between the bays, fields of rough stone, string course, sills."""
    d = math.dist(p, q)
    u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    n = (u[1], -u[0])

    def pt(s, o):
        return p[0] + u[0] * s + n[0] * o, p[1] + u[1] * s + n[1] * o

    def quad(s0, s1, b, e, o, mat):
        face(a, [(*pt(s0, o), b), (*pt(s1, o), b), (*pt(s1, o), e), (*pt(s0, o), e)], (*n, 0), mat)
    cs = [b[0] for b in bays]
    edges = [0.45] + [(c0 + c1) / 2 for c0, c1 in zip(cs, cs[1:])] + [d - 0.45]
    for s in edges:
        bar(a, pt(s - 0.35, 0.07), pt(s + 0.35, 0.07), z0, z1 - 0.45, 0.14, BRICK)
        bar(a, pt(s - 0.42, 0.1), pt(s + 0.42, 0.1), z1 - 0.75, z1 - 0.45, 0.2, BRICK)
    if rubble:
        for s0, s1, (c, wide) in zip(edges, edges[1:], bays):
            half = (3.3 if wide else 1.5) / 2 + 0.28
            for b, e in ((s0 + 0.36, c - half), (c + half, s1 - 0.36)):
                if e - b > 0.25:
                    for k in range(5):
                        quad(b, e, z0 + 0.35 + 1.25 * k, z0 + 0.35 + 1.25 * k + 0.95, 0.015, RUBBLE)
    for (c, wide) in bays:
        w = (3.3 if wide else 1.5) / 2 + 0.12
        bar(a, pt(c - w, 0.06), pt(c + w, 0.06), z0 + 0.78, z0 + 0.9, 0.16, STONE)
    bar(a, pt(-0.1, 0.13), pt(d + 0.1, 0.13), z1 - 0.45, z1 - 0.2, 0.26, BRICK)
    bar(a, pt(-0.2, 0.19), pt(d + 0.2, 0.19), z1 - 0.2, z1 - 0.02, 0.38, STONE)
    if first:
        bar(a, pt(-0.1, 0.1), pt(d + 0.1, 0.1), 0.0, z0 - 0.05, 0.2, LUSERNA)
    if brackets:
        m = int(d / 0.95)
        for i in range(m + 1):
            s = d * i / m
            bar(a, pt(s - 0.12, 0.45), pt(s + 0.12, 0.45), z1 + 0.05, z1 + 0.35, 0.5, STONE)
        bar(a, pt(-0.7, 0.42), pt(d + 0.7, 0.42), z1 + 0.35, z1 + 0.62, 0.86, BRICK)


# ---- roofs ----

def slope(a, p, q, r, s, mat=TILES):
    """Roof plane: eaves p-q, ridge r-s; rows of tiles run down the slope."""
    o, u = Vector(p), (Vector(q) - Vector(p)).normalized()
    pts = [p, q, r] + ([s] if s else [])

    def uv(v):
        w = Vector(v) - o
        k = w.dot(u)
        return k, (w - u * k).length
    face(a, pts, (0, 0, 1), mat, [uv(v) for v in pts])


def gable(a, x0, x1, y0, y1, z, rise, axis='y', over=0.8, ends=(True, True), wall_mat=BRICK):
    """Two slopes with the ridge along `axis`; the triangular ends in brick."""
    turn = (lambda u, v, h: (u, v, h)) if axis == 'y' else (lambda u, v, h: (v, u, h))
    u0, u1, v0, v1 = (x0, x1, y0, y1) if axis == 'y' else (y0, y1, x0, x1)
    m, k = (u0 + u1) / 2, rise / ((u1 - u0) / 2)
    e0, e1 = v0 - (over if ends[0] else 0), v1 + (over if ends[1] else 0)
    drop = z - over * k
    for s, u in ((-1, u0 - over), (1, u1 + over)):
        slope(a, turn(u, e0, drop + 0.25), turn(u, e1, drop + 0.25), turn(m, e1, z + rise + 0.25), turn(m, e0, z + rise + 0.25))
        q = [turn(u, e0, drop + 0.02), turn(u, e1, drop + 0.02), turn(m, e1, z + rise + 0.02), turn(m, e0, z + rise + 0.02)]
        face(a, q, (0, 0, -1), BRICK)
        face(a, [turn(u, e0, drop + 0.02), turn(u, e1, drop + 0.02), turn(u, e1, drop + 0.25), turn(u, e0, drop + 0.25)], turn(s, 0, 0), STONE)
        for v, w, on in ((e0, -1, ends[0]), (e1, 1, ends[1])):
            if on:
                face(a, [turn(u, v, drop - 0.12), turn(m, v, z + rise - 0.12), turn(m, v, z + rise + 0.25), turn(u, v, drop + 0.25)], turn(0, w, 0), STONE)
    for v, w, on in ((v0, -1, ends[0]), (v1, 1, ends[1])):
        if on:
            face(a, [turn(u0, v, z), turn(u1, v, z), turn(m, v, z + rise)], turn(0, w, 0), wall_mat)
    a.tube([turn(m, e0, z + rise + 0.24), turn(m, e1, z + rise + 0.24)], 0.13, TILES, seg=6)


def pane(a, c, w, b, e, y, out, arch=0.0, nx=2, bars=(), mat=GLASS, axis='x'):
    """A window laid on a wall that has no opening. axis: the direction the wall runs."""
    h = hole(0, w, b, e, 'dark', arch)

    def at(s, z, o):
        return (c + s, y + out * o, z) if axis == 'x' else (y + out * o, c + s, z)
    look = (0, out, 0) if axis == 'x' else (out, 0, 0)
    big = contour(dict(h, w=w + 0.24, b=b - 0.12, e=e + 0.12, arch=arch and arch + 0.12))
    face(a, [at(*v, 0.03) for v in big], look, WHITE)
    face(a, [at(*v, 0.05) for v in contour(h)], look, mat)
    for i in range(1, nx):
        s = -w / 2 + w * i / nx
        r = arch * math.sqrt(max(0, 1 - (s / (w / 2)) ** 2))
        face(a, [at(s - 0.03, b, 0.07), at(s + 0.03, b, 0.07), at(s + 0.03, e - arch + r, 0.07), at(s - 0.03, e - arch + r, 0.07)], look, WHITE)
    for f in bars:
        z = b + (e - b) * f
        face(a, [at(-w / 2, z - 0.03, 0.08), at(w / 2, z - 0.03, 0.08), at(w / 2, z + 0.03, 0.08), at(-w / 2, z + 0.03, 0.08)], look, WHITE)


def dormers(a, x0, x1, y0, y1, z, rise, axis, step=4.5, sides=(-1, 1), up=0.24, skip=lambda v: False):
    """A row of small brick dormers with their own little roofs on each slope."""
    turn = (lambda u, v: (u, v)) if axis == 'y' else (lambda u, v: (v, u))
    u0, u1, v0, v1 = (x0, x1, y0, y1) if axis == 'y' else (y0, y1, x0, x1)
    half = (u1 - u0) / 2
    m, n = (u0 + u1) / 2, max(1, int((v1 - v0 - 2) / step))
    for s in sides:
        for i in range(n):
            v = v0 + (v1 - v0) * (i + 0.5) / n
            if skip(v):
                continue
            u, base = m + s * half * (1 - up), z + rise * up
            deep = 1.9 / (rise / half)
            back = u - s * deep
            for w in (-0.75, 0.75):
                p = [(*turn(u, v + w), base), (*turn(u, v + w), base + 1.9), (*turn(back, v + w), base + 1.9)]
                face(a, p, (*turn(0, w), 0), BRICK)
            face(a, [(*turn(u, v - 0.75), base), (*turn(u, v + 0.75), base), (*turn(u, v + 0.75), base + 1.9), (*turn(u, v - 0.75), base + 1.9)], (*turn(s, 0), 0), BRICK)
            o = u + s * 0.04
            face(a, [(*turn(o, v - 0.5), base + 0.55), (*turn(o, v + 0.5), base + 0.55), (*turn(o, v + 0.5), base + 1.65), (*turn(o, v - 0.5), base + 1.65)], (*turn(s, 0), 0), WHITE)
            o = u + s * 0.06
            for w in (-0.24, 0.24):
                face(a, [(*turn(o, v + w - 0.19), base + 0.62), (*turn(o, v + w + 0.19), base + 0.62), (*turn(o, v + w + 0.19), base + 1.58), (*turn(o, v + w - 0.19), base + 1.58)], (*turn(s, 0), 0), GLASS)
            tip = u + s * 0.25
            far = u - s * min(deep + 0.75, half * (1 - up) - 0.1)
            for w in (-1, 1):
                slope(a, (*turn(tip, v + w * 0.95), base + 1.85), (*turn(far, v + w * 0.95), base + 1.85), (*turn(far, v), base + 2.45), (*turn(tip, v), base + 2.45))
            face(a, [(*turn(u, v - 0.75), base + 1.9), (*turn(u, v + 0.75), base + 1.9), (*turn(u, v), base + 2.4)], (*turn(s, 0), 0), BRICK)


# ---- inside ----

def vault(a, x0, x1, y0, y1, nx, ny, z0, z1, mat=PLASTER, cross=True, n=8):
    """A ceiling of nx x ny bays seen from below: cross vaults (or, with cross=False, lowered sail vaults)."""
    def arc(t):
        return math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2))
    bx, by = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            rows = []
            for v in range(n + 1):
                row = []
                for u in range(n + 1):
                    p, q = arc(u / n), arc(v / n)
                    k = max(p, q) if cross else min(1, 0.55 * (p + q))
                    row.append((x0 + bx * (i + u / n), y0 + by * (j + v / n), z0 + (z1 - z0) * k))
                rows.append(row)
            a.grid(rows, mat, flip=True)


def flight(a, x, y, z0, z1, n, tread, axis, mat=LUSERNA, under=PLASTER, thick=0.28):
    """Steps from z0 to z1. axis 'x': they climb along x from x[0] to x[1] (either way), y is the width; 'y': the other way."""
    along, across = (x, y) if axis == 'x' else (y, x)
    s = 1 if along[1] > along[0] else -1
    rise = (z1 - z0) / n
    w0, w1 = sorted(across)
    top = [(along[0], z0)]
    for i in range(n):
        top += [(along[0] + s * tread * i, z0 + rise * (i + 1)), (along[0] + s * tread * (i + 1), z0 + rise * (i + 1))]
    end = along[0] + s * tread * n

    def at(u, w, z):
        return (u, w, z) if axis == 'x' else (w, u, z)
    for (u0, h0), (u1, h1) in zip(top, top[1:]):
        look = at(0, 0, 1) if h0 == h1 else at(-s, 0, 0)
        face(a, [at(u0, w0, h0), at(u0, w1, h0), at(u1, w1, h1), at(u1, w0, h1)], look, mat)
    low = [(along[0] + s * thick / rise * tread * 0.6, z0), (end, z1 - thick)]
    face(a, [at(low[0][0], w0, low[0][1]), at(low[0][0], w1, low[0][1]), at(low[1][0], w1, low[1][1]), at(low[1][0], w0, low[1][1])], (0, 0, -1), under)
    for w, o in ((w0, -1), (w1, 1)):
        patch(a, top + [low[1], low[0]], [], lambda u, z, w=w: at(u, w, z), at(0, o, 0), under)
    a.collide_hull([at(u, w, z) for w in (w0, w1) for u, z in (
        (along[0], z0), (along[0], z0 - 0.05), (end, z1), (end + s * 0.05, z1), (end + s * 0.05, z1 - thick - 0.1))])


def rail(a, pts, mat=BLACK, h=1.0, step=0.14, hard=True):
    """Handrail over the points (x, y, floor height), with upright bars."""
    a.tube([(x, y, z + h) for x, y, z in pts], 0.025, mat, seg=6)
    a.tube([(x, y, z + 0.1) for x, y, z in pts], 0.012, mat, seg=4)
    for p, q in zip(pts, pts[1:]):
        d = math.dist(p[:2], q[:2])
        n = max(1, round(d / step))
        for i in range(n + 1):
            t = i / n
            x, y, z = (p[k] + (q[k] - p[k]) * t for k in range(3))
            r = 0.02 if i in (0, n) else 0.009
            a.box((r * 2, r * 2, h), (x, y, z + h / 2), mat)
        if hard and d > 0.05:
            nx, ny = -(q[1] - p[1]) / d * 0.04, (q[0] - p[0]) / d * 0.04
            a.collide_hull([(v[0] + s * nx, v[1] + s * ny, v[2] + z) for v in (p, q) for s in (-1, 1) for z in (0, h)])


def sill(a, x, y, z, mat=LUSERNA):
    """Floor of a doorway, as deep as the wall."""
    flat(a, rect(*x, *y), z + 0.003, mat)
    solid(a, x, y, (z - 0.3, z))


def lamp(a, x, y, z, w=0.3, d=1.4):
    flat(a, rect(x - w / 2, x + w / 2, y - d / 2, y + d / 2), z - 0.05, LIGHT, down=True)
    for p, q in zip(rect(x - w / 2, x + w / 2, y - d / 2, y + d / 2), rect(x - w / 2, x + w / 2, y - d / 2, y + d / 2)[1:] + [(x - w / 2, y - d / 2)]):
        face(a, [(*p, z - 0.05), (*q, z - 0.05), (*q, z), (*p, z)], (p[0] + q[0] - 2 * x, p[1] + q[1] - 2 * y, 0), WHITE)


class Room:
    """The axes of a room: u across, seen from the seats to the right of the board's middle; v from the board to the back."""

    def __init__(self, x0, x1, y0, y1, board):
        self.box, self.board = (x0, x1, y0, y1), board
        self.width, self.depth = (x1 - x0, y1 - y0) if board[1] else (y1 - y0, x1 - x0)
        self.o = {'-y': ((x0 + x1) / 2, y0), '+y': ((x0 + x1) / 2, y1), '-x': (x0, (y0 + y1) / 2), '+x': (x1, (y0 + y1) / 2)}[
            ('+' if sum(board) > 0 else '-') + ('y' if board[1] else 'x')]
        self.back = (-board[0], -board[1])
        self.side = (-board[1], board[0])

    def p(self, u, v):
        return self.o[0] + self.side[0] * u + self.back[0] * v, self.o[1] + self.side[1] * u + self.back[1] * v

    def bar(self, a, u, v, z, mat, hard=False):
        c = [self.p(u[i], v[j]) for i in (0, 1) for j in (0, 1)]
        xs, ys = sorted({round(p[0], 4) for p in c}), sorted({round(p[1], 4) for p in c})
        span(a, (xs[0], xs[-1]), (ys[0], ys[-1]), z, mat, hard)


def teacher(a, r, z, colour=None, high=2.6):
    """Blackboard, desk on a low platform, screen, projector."""
    w = min(4.2, r.width * 0.42)
    r.bar(a, (-w / 2, w / 2), (0.03, 0.09), (z + 0.95, z + 2.2), DARK)
    for e in (-w / 2 - 0.03, w / 2 + 0.03, 0):
        r.bar(a, (e - 0.03, e + 0.03), (0.02, 0.11), (z + 0.9, z + 2.25), GREY)
    r.bar(a, (-w / 2, w / 2), (0.08, 0.16), (z + 0.88, z + 0.94), GREY)
    r.bar(a, (-1.3, 1.3), (1.45, 2.15), (z + 0.72, z + 0.76), WOOD)
    r.bar(a, (-1.25, 1.25), (2.05, 2.09), (z + 0.05, z + 0.72), WOOD)
    for u in (-1.22, 1.22):
        r.bar(a, (u - 0.03, u + 0.03), (1.5, 2.05), (z, z + 0.72), WOOD)
    r.bar(a, (0.55, 0.95), (1.7, 1.74), (z + 0.8, z + 1.08), BLACK)
    r.bar(a, (-1.3, 1.3), (1.45, 2.15), (z, z + 0.76), None, True)
    if high > 2.9:
        r.bar(a, (w / 2 + 0.4, w / 2 + 2.6), (0.05, 0.08), (z + 1.0, z + 2.6), WHITE)
    if colour:
        r.bar(a, (-r.width / 2 + 0.02, r.width / 2 - 0.02), (0.005, 0.02), (z + 0.55, z + 0.8), colour)


def seats(chairs, a, r, z, count, du=0.58, dv=1.0, v0=3.4, blocks=2, side=1.2, mid=1.5, pillars=None, rise=0.0, desk=0.4, pc=False):
    """`count` seats in rows with aisles; chairs: the mesh of the seats, a: what is solid. Rows skip the pillars' line."""
    room = (r.width - 2 * side - (blocks - 1) * mid) / blocks
    n = int(room / du + 1e-6)
    left, v, k, runs = count, v0, 0, []
    while left > 0:
        if pillars is not None and pillars - 1.15 < v < pillars + 0.75:
            v = pillars + 0.75
            runs.append(None)
        assert v + 0.45 < r.depth, 'no room for {} seats: {} left at {:.1f} of {:.1f} m'.format(count, left, v, r.depth)
        h = z + rise * k
        for b in range(blocks):
            c = -r.width / 2 + side + room / 2 + b * (room + mid)
            m = min(n, left)
            if not m:
                continue
            left -= m
            for i in range(m):
                chair(chairs, r, c + (i - (m - 1) / 2) * du, v, h)
            w = m * du / 2
            r.bar(chairs, (c - w, c + w), (v - 0.52, v - 0.52 + desk), (h + 0.71, h + 0.74), PLY)
            r.bar(chairs, (c - w, c + w), (v - 0.5, v - 0.48), (h + 0.36, h + 0.71), BLACK)
            for e in (c - w + 0.03, c, c + w - 0.03):
                r.bar(chairs, (e - 0.02, e + 0.02), (v - 0.5, v - 0.44), (h, h + 0.71), BLACK)
            if pc:
                for i in range(m):
                    u = c + (i - (m - 1) / 2) * du
                    r.bar(chairs, (u - 0.25, u + 0.25), (v - 0.46, v - 0.43), (h + 0.84, h + 1.15), BLACK)
                    r.bar(chairs, (u - 0.04, u + 0.04), (v - 0.44, v - 0.4), (h + 0.74, h + 0.86), GREY)
                    r.bar(chairs, (u - 0.2, u + 0.2), (v - 0.36, v - 0.22), (h + 0.74, h + 0.76), GREY)
        runs.append((v, h))
        v += dv
        k += 1
    # one solid for each uninterrupted run of rows of each block
    for b in range(blocks):
        c = -r.width / 2 + side + room / 2 + b * (room + mid)
        w = n * du / 2
        run = []
        for x in runs + [None]:
            if x:
                run.append(x)
            elif run:
                (va, ha), (vb, hb) = run[0], run[-1]
                a.collide_hull([(*r.p(c + s * w, q), h) for s in (-1, 1) for q, h in ((va - 0.52, z - 0.1), (vb + 0.3, z - 0.1), (va - 0.52, ha + 0.75), (vb + 0.3, hb + 0.8))])
                run = []
    return v


def chair(a, r, u, v, z):
    """Flip seat of orange plywood: pan and back, both seen from either side, on a black foot."""
    b = bmesh.new()

    def q(pts):
        vs = [(*r.p(u + s, v + d), z + h) for s, d, h in pts]
        b.faces.new([b.verts.new(p) for p in vs])
        b.faces.new([b.verts.new(p) for p in reversed(vs)])
    q(((-0.21, -0.08, 0.45), (0.21, -0.08, 0.45), (0.21, 0.27, 0.43), (-0.21, 0.27, 0.43)))
    q(((-0.21, 0.27, 0.52), (0.21, 0.27, 0.52), (0.21, 0.35, 0.86), (-0.21, 0.35, 0.86)))
    a._add(b, PLY, smooth=False)
    b = bmesh.new()
    q(((-0.03, 0.28, 0.0), (0.03, 0.28, 0.0), (0.03, 0.3, 0.6), (-0.03, 0.3, 0.6)))
    a._add(b, BLACK, smooth=False)
