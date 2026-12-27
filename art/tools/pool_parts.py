"""Parts shared by the public pools of Santa Rita (A7): walls with doors, the pool with its lanes, wooden arches, changing rooms.

Used by build_aquatica.py, build_piscina_sebastopoli.py and build_torino_nuoto.py. All shapes are generic and invented; what is real
of each place is said at the top of its own script. The water is about 1.1 m deep everywhere, so that who falls in can walk out by the
slope in one corner.
"""
import json
import math

import bmesh
import bpy

import build_pala_inalpi as pala
import nt_art as nt
from build_san_marino_11 import text
from nt_art import Asset, Vector

WHITE, CREAM, DECK, BLUE = 'M_Tiles_White', 'M_Tiles_Cream', 'M_Tiles_Grey', 'M_Paint_Blue'
WOOD, TIMBER, STEEL, GREEN = 'M_Wood_Glulam', 'M_Wood_Bench', 'M_Metal_Grey', 'M_Metal_DarkGreen'
PLASTER, ROOF, DARK, BULB, DEEP = 'M_Plaster_White', 'M_Roof_Flat', 'M_Glass_Dark', 'M_Light_White', 'M_Water_Deep'
SKY, RED, PAINT, CONC = 'M_Paint_Sky', 'M_Paint_Red', 'M_Paint_White', 'M_Concrete_Fair'


class Place(Asset):
    """An asset with its own lamps; two-sided sheets are two sheets 1.5 cm apart (in one plane they would shade each other black)."""

    def __init__(self, *args):
        super().__init__(*args)
        self.lamps = []

    def quad(self, points, mat, uvs=None, both=False, **kw):
        super().quad(points, mat, uvs=uvs, **kw)
        if both:
            v = [Vector(p) for p in points]
            n = (v[1] - v[0]).cross(v[2] - v[0]).normalized() * -0.015
            super().quad([tuple(p + n) for p in v][::-1], mat, uvs=uvs[::-1] if uvs else None, **kw)
        return self

    def face(self, points, mat, toward=(0, 0, 1), **kw):
        """A flat face that looks `toward`, whatever the order of its points."""
        v = [Vector(p) for p in points]
        n = sum(((v[i] - v[0]).cross(v[i + 1] - v[0]) for i in range(1, len(v) - 1)), Vector())
        return self.quad(points if n.dot(Vector(toward)) >= 0 else points[::-1], mat, **kw)

    def loft(self, rows, mat, **kw):
        """A closed section carried along a line; the faces look outwards, whatever the order of the points."""
        a, b = [Vector(p) for p in rows[0]], [Vector(p) for p in rows[1]]
        middle = sum(a, Vector()) / len(a)
        out = 0.0
        for i in range(len(a)):
            j = (i + 1) % len(a)
            n = (a[j] - a[i]).cross(b[j] - a[i])
            out += n.dot((a[i] + a[j]) / 2 - middle)
        return self.grid(rows, mat, smooth=False, close_u=True, flip=out < 0, **kw)

    def collide_hull(self, points):
        """Points that a slight twist leaves inside the shape are dropped (Unreal wants corners only)."""
        b = bmesh.new()
        for p in points:
            b.verts.new(p)
        inside = bmesh.ops.convex_hull(b, input=b.verts)['geom_interior']
        gone = {tuple(round(c, 4) for c in v.co) for v in inside if isinstance(v, bmesh.types.BMVert)}
        b.free()
        return super().collide_hull([p for p in points if tuple(round(c, 4) for c in Vector(p)) not in gone])

    def flight(self, x0, x1, y0, y1, z0, z1, n, axis, mat):
        """Steps from z0 to z1; climbs from x0 to x1 (axis 'x') or from y0 to y1 (axis 'y'); open underneath."""
        for k in range(n):
            z = z0 + (z1 - z0) * (k + 1) / n
            a, b = ((x0, x1) if axis == 'x' else (y0, y1))
            s0, s1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            box = (s0, s1, y0, y1) if axis == 'x' else (x0, x1, s0, s1)
            self.block(*box, z - 0.3, z, mat, False)
        hull = []
        for t, z in ((0, z0), (1, z1)):
            for w in (0, 1):
                x, y = ((x0, x1)[t], (y0, y1)[w]) if axis == 'x' else ((x0, x1)[w], (y0, y1)[t])
                hull += [(x, y, z), (x, y, z - 0.35)]
        self.collide_hull(hull)

    def rail(self, p, q, z, high=1.0, mat=STEEL):
        """Railing along x or y on a floor at z."""
        n = max(1, round(math.dist(p, q) / 0.14))
        for k in range(n + 1):
            x, y = p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n
            self.cyl(0.009, high, (x, y, z + high / 2), mat, seg=4, cap=False)
        self.box((abs(q[0] - p[0]) + 0.05, abs(q[1] - p[1]) + 0.05, 0.05), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + high), mat)
        self.collide((abs(q[0] - p[0]) + 0.08, abs(q[1] - p[1]) + 0.08, high), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + high / 2))

    def lamp(self, x, y, z, cd=22, reach=9, shape=True):
        self.lamps.append((x, y, z - 0.2, cd, reach))
        if shape:
            self.box((1.2, 0.3, 0.06), (x, y, z - 0.03), BULB)

    def block(self, x0, x1, y0, y1, z0, z1, mat, hard=True, **kw):
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        size, at = (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        if mat:
            self.box(size, at, mat, **kw)
        if hard:
            self.collide(size, at)

    def wall(self, p, q, z0, z1, mat, holes=(), t=0.3, back=None, low=None):
        """A wall along x or y. holes: (s0, s1, z0, z1, kind) in metres from p, kind 'open', 'dark' or 'grid'; `back`: material of the
        face on the left of who walks from p to q; low: (height, material) of a skirting of tiles on both faces."""
        d = math.dist(p, q)
        ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d

        def slab(s0, s1, a0, a1, m, v0, v1, hard):
            if s1 - s0 > 0.01 and a1 - a0 > 0.01:
                xs = [p[0] + ux * s - uy * v for s in (s0, s1) for v in (v0, v1)]
                ys = [p[1] + uy * s + ux * v for s in (s0, s1) for v in (v0, v1)]
                self.block(min(xs), max(xs), min(ys), max(ys), a0, a1, m, hard)

        def piece(s0, s1, a0, a1):
            slab(s0, s1, a0, a1, None, -t / 2, t / 2, True)
            cut = min(max(low[0], a0), a1) if low else a0
            slab(s0, s1, cut, a1, mat, -t / 2, 0 if back else t / 2, False)
            if back:
                slab(s0, s1, cut, a1, back, 0, t / 2, False)
            if low:
                slab(s0, s1, a0, cut, low[1], -t / 2 - 0.01, t / 2 + 0.01, False)
        cuts = sorted({0.0, d, *(v for h in holes for v in h[:2])})
        for s0, s1 in zip(cuts, cuts[1:]):
            z = z0
            for h in sorted((h for h in holes if h[0] < s1 - 1e-4 and h[1] > s0 + 1e-4), key=lambda h: h[2]):
                piece(s0, s1, z, h[2])
                z = h[3]
            piece(s0, s1, z, z1)
        for s0, s1, a0, a1, kind in holes:
            if kind == 'open':
                for s, w in ((s0, 0.06), (s1 - 0.06, 0.06)):
                    slab(s, s + w, a0, a1, STEEL, -t / 2 - 0.02, t / 2 + 0.02, False)
                slab(s0, s1, a1 - 0.06, a1, STEEL, -t / 2 - 0.02, t / 2 + 0.02, False)
                continue
            slab(s0, s1, a0, a1, None, -0.05, 0.05, True)
            if kind == 'dark':
                slab(s0, s1, a0, a1, DARK, -0.03, 0.03, False)
            n, m = max(1, round((s1 - s0) / 1.2)), max(1, round((a1 - a0) / 1.2))
            for i in range(n + 1):
                s = s0 + (s1 - s0 - 0.06) * i / n
                slab(s, s + 0.06, a0, a1, GREEN if kind == 'grid' else STEEL, -0.06, 0.06, False)
            for i in range(m + 1):
                a = a0 + (a1 - a0 - 0.06) * i / m
                slab(s0, s1, a, a + 0.06, GREEN if kind == 'grid' else STEEL, -0.06, 0.06, False)

    def floor(self, x0, x1, y0, y1, z, mat, holes=()):
        """A floor with rectangular holes (x0, x1, y0, y1), none overlapping in y; white underneath where one can walk below."""
        y, parts = y0, []
        for h in sorted(holes, key=lambda h: h[2]):
            parts += [(x0, x1, y, h[2]), (x0, h[0], h[2], h[3]), (h[1], x1, h[2], h[3])]
            y = h[3]
        for p in parts + [(x0, x1, y, y1)]:
            if p[1] - p[0] > 0.01 and p[3] - p[2] > 0.01:
                self.block(*p, z - 0.18, z, mat)
                if z > 2:
                    self.block(*p, z - 0.2, z - 0.18, PLASTER, False)

    # ---- the pool ----
    def basin(self, x0, x1, y0, y1, deck, lanes=0, axis='x', depth=1.05, blocks=1, flags=True, ropes=None, corner=(0, 0), exit_width=2.2,
              edge=CREAM, body=PAINT, top=SKY):
        """Water, edge, lanes along `axis`; blocks: -1 or 1, the end with the starting blocks (0 none); corner: where the slope is."""
        w = deck - 0.08
        bed = w - depth
        self.quad([(x0, y0, w), (x1, y0, w), (x1, y1, w), (x0, y1, w)], 'M_Water_Pool')
        self.collide((x1 - x0, y1 - y0, 0.3), ((x0 + x1) / 2, (y0 + y1) / 2, bed - 0.15))
        for a0, a1, b0, b1 in ((x0 - 0.6, x1 + 0.6, y0 - 0.6, y0), (x0 - 0.6, x1 + 0.6, y1, y1 + 0.6), (x0 - 0.6, x0, y0, y1), (x1, x1 + 0.6, y0, y1)):
            self.block(a0, a1, b0, b1, w - 0.3, deck + 0.02, edge, False)
            self.block(a0, a1, b0, b1, bed - 0.1, deck, None)
        for y in (y0 - 0.75, y1 + 0.75):
            self.box((x1 - x0 + 1.2, 0.22, 0.012), ((x0 + x1) / 2, y, deck + 0.004), PAINT)
        for x in (x0 - 0.75, x1 + 0.75):
            self.box((0.22, y1 - y0 + 1.7, 0.012), (x, (y0 + y1) / 2, deck + 0.004), PAINT)
        # the way out of the water: a slope along x in one corner, with rails
        sx, sy = (1, x0) if corner[0] == 0 else (-1, x1), (1, y0) if corner[1] == 0 else (-1, y1)
        xa, ya = sx[1], sy[1]
        run = depth * 2.9
        yb = ya + sy[0] * exit_width
        self.collide_hull([(x, y, z) for y in (ya, yb) for x, z in ((xa, bed - 0.1), (xa, deck), (xa + sx[0] * run, bed - 0.1), (xa + sx[0] * run, bed))])
        for k in range(2):
            self.box((0.32, exit_width, 0.05), (xa + sx[0] * (0.16 + 0.32 * k), (ya + yb) / 2, w + 0.01 - 0.05 * k), edge)
        for y in (ya + sy[0] * 0.06, yb):
            self.tube([(xa - sx[0] * 0.5, y, deck), (xa - sx[0] * 0.45, y, deck + 0.85), (xa + sx[0] * 0.5, y, deck + 0.8), (xa + sx[0] * 1.2, y, w - 0.05)], 0.022, STEEL, seg=6)
        if not lanes:
            return
        u0, u1, v0, v1 = (x0, x1, y0, y1) if axis == 'x' else (y0, y1, x0, x1)

        def at(u, v, z):
            return (u, v, z) if axis == 'x' else (v, u, z)

        def box(su, sv, sz, u, v, z, mat):
            self.box((su, sv, sz) if axis == 'x' else (sv, su, sz), at(u, v, z), mat)
        wide = (v1 - v0) / lanes
        ropes = ropes or ['M_GTT_Yellow', BLUE, 'M_Paint_Green']
        for i in range(lanes):
            c = v0 + wide * (i + 0.5)
            box(u1 - u0 - 4, 0.24, 0.004, (u0 + u1) / 2, c, w + 0.004, DEEP)
            for u in (u0 + 2, u1 - 2):
                box(0.24, 0.9, 0.004, u, c, w + 0.005, DEEP)
            for end in (-1, 1) if blocks == 2 else (blocks,):
                if end:
                    u = u1 + 0.35 if end > 0 else u0 - 0.35
                    su, sv = 0.5, 0.5
                    size = (su, sv, 0.6) if axis == 'x' else (sv, su, 0.6)
                    self.box(size, at(u, c, deck + 0.3), body).collide(size, at(u, c, deck + 0.3))
                    self.box((0.62, 0.52, 0.05) if axis == 'x' else (0.52, 0.62, 0.05), at(u, c, deck + 0.64), top)
                    look = at(-end, 0, 0)
                    text(self, str(i + 1), 0.28, at(u - end * 0.26, c, deck + 0.34), look, PAINT if body != PAINT else BLUE)
            if i:
                v, mat = v0 + wide * i, ropes[i % len(ropes)]
                length, n = u1 - u0 - 0.4, 6
                parts = [(u0 + 0.2, 3.0, RED), (u1 - 3.2, 3.0, RED), (u0 + 3.2, length - 6.0, mat)]
                for s, d, m in parts:
                    self.cyl(0.055, d, at(s + d / 2, v, w + 0.02), m, axis=axis, seg=n)
        if flags:
            for u in (u0 + 5, u1 - 5):
                for v in (v0 - 0.9, v1 + 0.9):
                    self.cyl(0.03, 1.9, at(u, v, deck + 0.95), STEEL, seg=6)
                self.tube([at(u, v0 - 0.9, deck + 1.88), at(u, (v0 + v1) / 2, deck + 1.72), at(u, v1 + 0.9, deck + 1.88)], 0.008, PAINT, seg=4)
                for k in range(int((v1 - v0) / 0.8)):
                    v = v0 + 0.4 + 0.8 * k
                    z = deck + 1.72 + 0.16 * abs(v - (v0 + v1) / 2) / ((v1 - v0) / 2)
                    self.quad([at(u, v - 0.12, z), at(u, v + 0.12, z), at(u, v, z - 0.3)], (SKY, PAINT)[k % 2], both=True)

    def ladder(self, x, y, deck, d):
        """Steel ladder on the edge at (x, y); d = (dx, dy) towards the water."""
        for s in (-0.25, 0.25):
            px, py = x - d[1] * s, y + d[0] * s
            self.tube([(px - d[0] * 0.5, py - d[1] * 0.5, deck), (px - d[0] * 0.35, py - d[1] * 0.35, deck + 0.75), (px + d[0] * 0.05, py + d[1] * 0.05, deck + 0.8),
                       (px + d[0] * 0.1, py + d[1] * 0.1, deck - 0.1)], 0.02, STEEL, seg=6)

    # ---- structure ----
    def arch(self, x, y0, y1, z0, rise, mat=WOOD, w=0.22, h=0.9, n=16, feet=True):
        """A wooden arch across y at x; its outer edge goes from (y0, z0) to (y1, z0)."""
        f = arc(y0, y1, z0, rise)
        for i in range(n):
            a, b = f(i / n), f((i + 1) / n)
            sect = []
            for y, z, ny, nz in (a, b):
                sect.append([(x + s * w / 2, y - ny * k, z - nz * k) for s, k in ((-1, 0), (1, 0), (1, h), (-1, h))])
            for k in range(4):
                p, q = sect
                self.quad([p[k], q[k], q[(k + 1) % 4], p[(k + 1) % 4]], mat)
        if feet:
            for s, y in ((1, y0), (-1, y1)):
                self.box((0.5, 1.1, 0.3), (x, y + s * 0.4, z0 + 0.15), CONC)
                self.collide((0.5, 1.2, 2.2), (x, y + s * 0.55, z0 + 1.1))

    def beam(self, p, q, w, h, mat=WOOD):
        """A beam whose top edge runs from p to q."""
        d = math.dist(p[:2], q[:2]) or 1
        nx, ny = -(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2
        v = [(e[0] + s * nx, e[1] + s * ny, e[2] - k) for e in (p, q) for k in (h, 0) for s in (-1, 1)]
        for f in ((0, 2, 6, 4), (5, 7, 3, 1), (2, 3, 7, 6), (4, 5, 1, 0), (1, 3, 2, 0), (4, 6, 7, 5)):
            self.quad([v[i] for i in f], mat)

    def bell(self, x, y, z):
        self.lathe([(0.0, 0.0), (0.2, 0.02), (0.13, 0.22), (0.06, 0.4), (0.0, 0.42)], (x, y, z), PAINT, seg=8)

    # ---- furniture ----
    def lockers(self, x0, x1, y0, y1, z, face, mat=SKY):
        """A row of lockers filling the rectangle; face: 'x-', 'x+', 'y-', 'y+' where the doors look."""
        self.block(x0, x1, y0, y1, z, z + 1.85, PAINT)
        along = 'y' if face[0] == 'x' else 'x'
        a0, a1 = (y0, y1) if along == 'y' else (x0, x1)
        n = max(1, round((a1 - a0) / 0.4))
        s = 1 if face[1] == '+' else -1
        out = (x1 if s > 0 else x0) if along == 'y' else (y1 if s > 0 else y0)
        for i in range(n):
            c = a0 + (a1 - a0) * (i + 0.5) / n
            wide = (a1 - a0) / n - 0.03
            size, at = ((0.02, wide, 1.75), (out + s * 0.01, c, z + 0.94)) if along == 'y' else ((wide, 0.02, 1.75), (c, out + s * 0.01, z + 0.94))
            self.box(size, at, mat if i % 2 else BLUE)

    def bench(self, x0, x1, y0, y1, z):
        self.box((x1 - x0, y1 - y0, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, z + 0.44), TIMBER)
        long_x = x1 - x0 > y1 - y0
        for t in (0.1, 0.9):
            if long_x:
                self.box((0.05, y1 - y0 - 0.04, 0.42), (x0 + (x1 - x0) * t, (y0 + y1) / 2, z + 0.21), STEEL)
            else:
                self.box((x1 - x0 - 0.04, 0.05, 0.42), ((x0 + x1) / 2, y0 + (y1 - y0) * t, z + 0.21), STEEL)
        self.collide((x1 - x0, y1 - y0, 0.47), ((x0 + x1) / 2, (y0 + y1) / 2, z + 0.235))

    def showers(self, x0, x1, y, z, s, n):
        """n showers on the wall at y, that looks towards s (1: +y)."""
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            self.box((0.12, 0.06, 0.3), (x, y + s * 0.03, z + 1.15), STEEL)
            self.tube([(x, y + s * 0.04, z + 1.2), (x, y + s * 0.04, z + 2.1), (x, y + s * 0.3, z + 2.12)], 0.014, STEEL, seg=5)
            self.cyl(0.07, 0.03, (x, y + s * 0.3, z + 2.08), STEEL, seg=8)
            if i:
                self.box((0.03, 0.8, 1.7), (x0 + (x1 - x0) * i / n, y + s * 0.42, z + 1.1), PAINT)
                self.collide((0.05, 0.8, 1.7), (x0 + (x1 - x0) * i / n, y + s * 0.42, z + 1.1))

    def counter(self, x0, x1, y0, y1, z):
        self.block(x0, x1, y0, y1, z, z + 1.02, SKY)
        self.box((x1 - x0 + 0.1, y1 - y0 + 0.1, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, z + 1.05), PAINT)
        self.box((0.45, 0.04, 0.3), ((x0 + x1) / 2, (y0 + y1) / 2, z + 1.28), 'M_Paint_Black')

    def rail_fence(self, x0, x1, y, high=2.0, mat=GREEN):
        """Railing along x."""
        for z in (0.15, high - 0.12):
            self.box((x1 - x0, 0.04, 0.04), ((x0 + x1) / 2, y, z), mat)
        for i in range(round((x1 - x0) / 0.15) + 1):
            self.cyl(0.011, high, (x0 + (x1 - x0) * i / round((x1 - x0) / 0.15), y, high / 2), mat, seg=4, cap=False)
        n = max(1, round((x1 - x0) / 2.5))
        for i in range(n + 1):
            self.box((0.07, 0.07, high + 0.1), (x0 + (x1 - x0) * i / n, y, high / 2 + 0.05), mat)
        self.collide((x1 - x0, 0.12, high), ((x0 + x1) / 2, y, high / 2))


def arc(y0, y1, z0, rise):
    """Parameter 0..1 -> (y, z, normal y, normal z) on a circle through (y0, z0) and (y1, z0), `rise` high in the middle."""
    half = abs(y1 - y0) / 2
    r = (half * half + rise * rise) / (2 * rise)
    c, top = (y0 + y1) / 2, math.asin(half / r) if rise <= half else math.pi - math.asin(half / r)

    def f(t):
        a = -top + 2 * top * t
        return c + r * math.sin(a), z0 + rise - r + r * math.cos(a), math.sin(a), math.cos(a)
    return f


def arc_z(y0, y1, z0, rise):
    half = abs(y1 - y0) / 2
    r = (half * half + rise * rise) / (2 * rise)
    return lambda y: z0 + rise - r + math.sqrt(max(0, r * r - (y - (y0 + y1) / 2) ** 2))


def place(name, frame, world, hides, landmarks, opening, instead, lamps, keep=()):
    """Writes the place into art/placements.json."""
    path = nt.ART / 'placements.json'
    old = json.loads(path.read_text(encoding='utf-8'))

    def out(points):
        return [[round(v, 2) for v in world(*p)] for p in points]
    old['landmarks'][name] = dict(at=list(frame[0]), front=list(frame[1]),
                                  **(dict(hides=hides, replacesLandmarks=landmarks, opening=out(opening)) if hides else {}))
    old['props'][name] = dict(**(dict(instead=out(instead)) if instead else {}), keepClear=[[*out([p])[0], r] for p, r in keep],
                              lights=[[*out([(x, y)])[0], round(z, 2), cd, reach] for x, y, z, cd, reach in lamps], instances={})
    path.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


def run(args, a, ways, ground, views, short, put, below=-1.6):
    """Checks the ways, writes the files, draws the pictures. ground: boxes (x0, x1, y0, y1) where the city's ground is at 0;
    below: height of the plane under the pictures."""
    print('  ', a.name, sum(len(f.verts) - 2 for f in a.bm.faces), 'triangles,', len(a.ucx), 'collision shapes,', len(a.lamps), 'lamps')
    pala.ROUTES, pala.HX, pala.HY = ways, 1e3, 1e3
    g = Asset('Ground_Check', 'Landmarks', 1)
    for x0, x1, y0, y1 in ground:
        g.collide((x1 - x0, y1 - y0, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, -0.1))
    bad = pala.check_routes([a, g])
    wanted, draft = [v for v in args if v not in ('draft', 'none')], 'draft' in args
    assert not bad or draft, bad
    if not draft and not wanted:
        a.export()
        put()
        nt.write_qa('A7_' + short, [a])
    a.place()
    if not draft and not wanted:
        nt.save(short)
    if 'none' in args:
        return
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, 35), ground=False)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, below))
    for x, y, z, cd, _r in a.lamps:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size = cd * 6, 0.3
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in views.items():
        if not wanted or name in wanted:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_{}_{}.jpg'.format(short, name), (720, 480) if draft else (1200, 800), 8 if draft else 16)
