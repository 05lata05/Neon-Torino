"""Cars most common in Turin (A6): seven models by class and size, to park, to drive and for the traffic.

    blender --background --python art/tools/build_cars_turin.py            (`-- none`: only the files; `-- draft`: small pictures)

Which cars: the best-selling models in Italy in 2025 and their ranking since 2012 (registrations, whole Italy: no table by
model was found for Turin or Piedmont). Links in art/refs/README.md. Every model stands for a class of that list and has its
published length, width, height, wheelbase and wheels; how each one drives is in
unreal/NeonTorino/Config/DefaultGame.ini, section [/Script/NeonTorino.CarSpecs].

    SM_Car_City_Square  the squared-off tall city car, first in Italy every year since 2012     3.69 m
    SM_Car_Retro        the small round three-door, in the first ten from 2012 to 2023          3.57 m
    SM_Car_Chic         the small elegant five-door, in the first ten from 2012 to 2024         3.84 m
    SM_Car_Supermini    the plain five-door supermini, second in 2025                           4.09 m
    SM_Car_Crossover    the small crossover, third in 2025                                      4.08 m
    SM_Car_Offroad      the family 4x4, seventh in 2025                                         4.34 m
    SM_Car_Old_4x4      the boxy little 4x4 of the 1980s, still seen in the streets and hills   3.38 m

Invented details: the shapes. Each has the proportions of its class but copies no real car: no brands, logos, names of real
models or readable plates (docs/TEAM.md). Tracks not published are estimated from the width.

Same contract as build_vehicles.py: <name> complete, <name>_Body without wheels, wheels = SM_Car_Wheel scaled to the radius;
the paint is the first slot; pivot in the middle on the ground, front towards Blender's -Y.
How it is made: the body is one smooth skin through cross sections every few centimetres, wheel arches cut out; windows,
lamps, grilles and joints are flat outlines projected onto it. Photos of the class were looked at for the usual features (dark lower
half of the old 4x4, dark roof of the crossover), never copied; list in art/refs/README.md.
"""
import bisect
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import build_vehicles  # noqa: E402
import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

GLASS, TYRE, BLACK, GREY = 'M_Glass_Dark', 'M_Rubber_Black', 'M_Metal_Black', 'M_Metal_Grey'
WHITE, RED, AMBER = 'M_Light_White', 'M_Light_Red', 'M_Light_Amber'
BUDGET = 25000


def rounded(points, r, seg=5, closed=True):
    """The polyline with its corners rounded; r: one radius or one for each corner."""
    n = len(points)
    out = []
    for i, p in enumerate(points):
        p = Vector(p)
        if not closed and i in (0, n - 1):
            out.append(tuple(p))
            continue
        a, b = Vector(points[i - 1]) - p, Vector(points[(i + 1) % n]) - p
        rr = r[i] if isinstance(r, (list, tuple)) else r
        if rr <= 0:
            out.append(tuple(p))
            continue
        t = min(rr, a.length * 0.48, b.length * 0.48)
        a, b = p + a.normalized() * t, p + b.normalized() * t
        for k in range(seg + 1):
            q = k / seg
            out.append(tuple(a * (1 - q) ** 2 + p * 2 * q * (1 - q) + b * q * q))
    return out


class Curve:
    """A value along the car: straight pieces with rounded corners."""

    def __init__(self, points, r=0.12):
        pts = rounded(points, r, 6, closed=False)
        self.x, self.y = [p[0] for p in pts], [p[1] for p in pts]

    def __call__(self, x):
        i = min(max(bisect.bisect_right(self.x, x), 1), len(self.x) - 1)
        x0, x1, y0, y1 = self.x[i - 1], self.x[i], self.y[i - 1], self.y[i]
        return y0 + (y1 - y0) * min(1, max(0, (x - x0) / max(1e-9, x1 - x0)))


class Car:
    """All lengths in metres; f = forward from the middle of the car, z = up, x = to the side.
    top, belt, sill: heights along f; roof: half width of the top along f; plan: half width at the waist along f."""

    def __init__(self, name, paint, size, axles, r, **shape):
        self.name, self.paint, (self.L, self.w, self.h), self.axles, self.r = name, paint, size, axles, r
        self.F, self.R = self.L / 2, -self.L / 2
        self.w /= 2
        for k, v in dict(bow=0.16, stern=0.10, nose_lean=0.05, tail_lean=0.04, edge=0.07, crown=0.025, flare=0.0, tuck=0.05, crease=0.012,
                         extra=None, dark_roof=None, belt_r=0.4, roof_r=0.10).items():
            setattr(self, k, shape.pop(k, v))
        self.top, self.belt = Curve(shape['top'], shape.pop('top_r', 0.14)), Curve(shape['belt'], self.belt_r)
        self.sill, self.roof = Curve(shape['sill'], 0.2), Curve(shape['roof'], 0.25)
        self.parts = shape['parts']

    # ---- skin ----
    def half(self, f, inset=0.0):
        """Half of the cross section, from the middle of the floor to the middle of the roof: always the same number of points."""
        s, b, t, wt = self.sill(f), self.belt(f), self.top(f), self.roof(f)
        w = self.w
        flare = sum(self.flare * math.exp(-((f - a) / (self.r * 0.95)) ** 4) for a in self.axles)
        w0 = w - self.flare
        b = min(b, t - 0.012)
        side = [(w0 * 0.90 - self.tuck, s), (w0 - self.tuck * 0.55, s + 0.02), (w0 - self.tuck * 0.18 + flare * 0.7, s + 0.10),
                (w0 + flare, s + (b - s) * 0.42), (w0 + flare * 0.7, s + (b - s) * 0.62), (w0 - 0.002, b - 0.13),
                (w0 - self.crease, b - 0.09), (w0 - self.crease - 0.006, b - 0.045), (w0 - self.crease - 0.022, b - 0.012), (w0 - self.crease - 0.045, b)]
        x0, z0 = side[-1]
        wt = min(wt, x0 - 0.01)
        rise = t - z0
        e = min(self.roof_r, rise * 0.45)
        lean = (x0 - wt)
        for k in (0.12, 0.30, 0.50, 0.70):
            q = k * (1 - e / max(rise, 1e-6) * 0.9)
            side.append((x0 - lean * q ** 1.12, z0 + rise * q))
        xe, ze = side[-1]
        for k in (0.25, 0.5, 0.75, 1.0):  # the round edge of the roof
            a = k * math.pi / 2
            side.append((xe - (xe - wt * 0.80) * (1 - math.cos(a)) * 1.0, ze + (t - ze) * math.sin(a)))
        c = self.crown * min(1, wt / 0.5)
        for k in (0.55, 0.28):
            side.append((wt * k, t + c * (1 - (k / 0.8) ** 2)))
        pts = [(0, s), (w0 * 0.45, s)] + side + [(0, t + c)]
        if inset:
            zc = (s + t) / 2
            hh = max(0.05, (t - s) / 2)
            pts = [(x * (1 - inset / w), zc + (z - zc) * (1 - inset / hh)) for x, z in pts]
        return pts

    def bend(self, x, f, z):
        """Nose and tail are round seen from above and lean back seen from the side."""
        u = abs(x) / self.w
        if f > 0:
            k = min(1, max(0, (f - (self.F - 0.75)) / 0.75)) ** 1.6
            return f - k * (self.bow * u ** 2.6 + self.nose_lean * abs((z - 0.48) / 0.4) ** 1.7)
        k = min(1, max(0, ((self.R + 0.6) - f) / 0.6)) ** 1.6
        return f + k * (self.stern * u ** 2.8 + self.tail_lean * abs((z - 0.55) / 0.45) ** 1.7)

    def shell(self):
        mats = [self.paint, BLACK]
        e = self.edge
        steps = [(self.R + e * (1 - math.cos(a)), e * (1 - math.sin(a))) for a in (0.0, 0.35, 0.75, 1.15)]
        steps += [(self.R + e + (self.L - 2 * e) * i / 62, 0.0) for i in range(63)]
        steps += [(self.F - e * (1 - math.cos(a)), e * (1 - math.sin(a))) for a in (1.15, 0.75, 0.35, 0.0)]
        bm = bmesh.new()
        rows = []
        for f, inset in steps:
            half = self.half(f, inset)
            loop = half + [(-x, z) for x, z in reversed(half[1:-1])]
            rows.append([bm.verts.new((x, -self.bend(x, f, z), z)) for x, z in loop])
        n = len(rows[0])
        for (f0, _i), a, b in zip(steps, rows, rows[1:]):
            for k in range(n):
                q = (k + 1) % n
                f = bm.faces.new((a[k], a[q], b[q], b[k]))
                top = self.dark_roof and self.dark_roof[0] < f0 < self.dark_roof[1] and 16 <= k < n - 16
                f.material_index = 1 if k in (0, 1, n - 1, n - 2) or top else 0
        m = n // 2  # index of the middle of the roof
        for row, f0 in ((rows[0], self.R), (rows[-1], self.F)):  # the two ends, closed by a grid
            lines = []
            for k in range(1, m):
                p, q = row[k], row[n - k]
                mid = []
                for i in range(1, 8):
                    x = p.co.x + (q.co.x - p.co.x) * i / 8
                    mid.append(bm.verts.new((x, -self.bend(x, f0, p.co.z), p.co.z)))
                lines.append([p] + mid + [q])
            for a, b in zip(lines, lines[1:]):
                for i in range(8):
                    bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
            for end, line in ((row[0], lines[0]), (row[m], lines[-1])):
                for i in range(8):
                    bm.faces.new((end, line[i], line[i + 1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        skin = BVHTree.FromBMesh(bm)  # before the arches are cut: joints and trims run up to them
        me = bpy.data.meshes.new('shell')
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new('shell', me)
        for s in mats:
            me.materials.append(nt.material(s))
        bpy.context.scene.collection.objects.link(ob)
        cutters = []
        for f in self.axles:
            c = bmesh.new()
            for s in (-1, 1):
                bmesh.ops.create_cone(c, cap_ends=True, segments=40, radius1=self.r + 0.045, radius2=self.r + 0.045, depth=0.42,
                                      matrix=Matrix.Translation((s * (self.w - 0.10), -f, self.r + 0.012)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
            for fc in c.faces:
                fc.material_index = 1
            cm = bpy.data.meshes.new('cut')
            c.to_mesh(cm)
            c.free()
            for s in mats:
                cm.materials.append(nt.material(s))
            co = bpy.data.objects.new('cut', cm)
            bpy.context.scene.collection.objects.link(co)
            b = ob.modifiers.new('b', 'BOOLEAN')
            b.operation, b.object, b.solver = 'DIFFERENCE', co, 'EXACT'
            cutters.append(co)
        deps = bpy.context.evaluated_depsgraph_get()
        out = bpy.data.meshes.new_from_object(ob.evaluated_get(deps), depsgraph=deps)
        res = bmesh.new()
        res.from_mesh(out)
        for o in [ob] + cutters:
            bpy.data.objects.remove(o)
        return res, mats, skin

    # ---- things laid on the skin ----
    VIEWS = {  # (u, v) of the outline -> ray (origin, direction)
        'left': lambda u, v: ((3, -u, v), (-1, 0, 0)), 'right': lambda u, v: ((-3, -u, v), (1, 0, 0)),
        'front': lambda u, v: ((u, -6, v), (0, 1, 0)), 'rear': lambda u, v: ((u, 6, v), (0, -1, 0)),
        'above': lambda u, v: ((u, -v, 4), (0, 0, -1))}

    def hit(self, view, u, v):
        o, d = self.VIEWS[view](u, v)
        p, n, _i, _d = self.skin.ray_cast(Vector(o), Vector(d))
        return p, n

    def lay(self, a, view, outline, mat, out=0.006, cell=0.07):
        """A flat outline (u, v) projected on the skin, `out` metres above it. In 'left' u = f; the other views in their own axes."""
        b = bmesh.new()
        b.faces.new([b.verts.new((u, v, 0)) for u, v in outline])
        for ax in (0, 1):
            lo, hi = min(p[ax] for p in outline), max(p[ax] for p in outline)
            n = int((hi - lo) / cell)
            for k in range(1, n + 1):
                at, nm = [0, 0, 0], [0, 0, 0]
                at[ax], nm[ax] = lo + (hi - lo) * k / (n + 1), 1
                bmesh.ops.bisect_plane(b, geom=list(b.verts) + list(b.edges) + list(b.faces), plane_co=at, plane_no=nm)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        away = Vector(self.VIEWS[view](0, 0)[1])
        moved = {}
        for v in b.verts:
            u, z = v.co.x, v.co.y
            p, n = self.hit(view, u, z)
            for _k in range(8):  # just past the corner of the body: pulled back onto it
                if p is None:
                    u *= 0.985
                    p, n = self.hit(view, u, z)
            assert p is not None, '{}: {} falls off the body at {:.2f}, {:.2f} ({})'.format(self.name, mat, u, z, view)
            if n.dot(away) > 0:
                n = -n
            moved[v] = p + n * out
        for v, p in moved.items():
            v.co = p
        b.normal_update()
        if sum(f.normal.dot(away) * f.calc_area() for f in b.faces) > 0:
            bmesh.ops.reverse_faces(b, faces=b.faces)
        a._add(b, mat, None, smooth=True)

    def both(self, a, outline, mat, out=0.006, cell=0.07, view='left'):
        """The same on the two sides of the car (view 'left') or on the two halves of front and rear."""
        if view == 'left':
            self.lay(a, 'left', outline, mat, out, cell)
            self.lay(a, 'right', outline, mat, out, cell)
        else:
            self.lay(a, view, outline, mat, out, cell)
            self.lay(a, view, [(-u, v) for u, v in outline], mat, out, cell)

    def joint(self, a, pts, view='left', w=0.007, mat=TYRE, out=0.0035, twice=True):
        """A dark line along a polyline: gaps of doors, bonnet and tailgate."""
        path = [Vector(p) for p in pts]
        for p, q in zip(path, path[1:]):
            d = (q - p).normalized()
            n = Vector((-d.y, d.x)) * w / 2
            p, q = p - d * w * 0.4, q + d * w * 0.4
            outline = [tuple(p - n), tuple(q - n), tuple(q + n), tuple(p + n)]
            if twice:
                self.both(a, outline, mat, out, 0.10, view)
            else:
                self.lay(a, view, outline, mat, out, 0.10)

    def windows(self, a):
        """Black surround, then the dark glasses."""
        side = self.parts['side']
        self.both(a, rounded(side['surround'], side.get('r', 0.05)), BLACK if side.get('pillars', True) else self.paint, 0.006, 0.045)
        for g in side['glass']:
            self.both(a, rounded(g, side.get('gr', 0.03)), GLASS, 0.010)
        for u0, v0, u1, v1, hw0, hw1, view, r in self.parts['screens']:  # windscreen, rear window: seen from above or from behind
            for grow, mat, out in ((0.028, BLACK, 0.004), (0.0, GLASS, 0.008)):
                o = [(-hw0 - grow, v0 - grow), (hw0 + grow, v0 - grow), (hw1 + grow, v1 + grow), (-hw1 - grow, v1 + grow)]
                self.lay(a, view, rounded(o, r + grow * 0.5), mat, out + 0.002, 0.05)

    def details(self, a):
        F, w = self.F, self.w
        side = self.parts['side']
        self.windows(a)
        # doors, handles, sills
        for d in side['joints']:
            self.joint(a, d)
        for f, z in side['handles']:
            for s, view in ((1, 'left'), (-1, 'right')):
                p, n = self.hit(view, f, z)
                a.box((0.026, 0.16, 0.026), tuple(p + n * 0.014 * (1 if n.x * s > 0 else -1)), side.get('handle', self.paint), bevel=0.009, seg=2)
        if 'strip' in side:  # rubber strip along the doors
            f0, f1, z0, z1 = side['strip']
            self.both(a, rounded([(f0, z0), (f1, z0), (f1, z1), (f0, z1)], 0.02, 3), BLACK, 0.012)
        if 'cladding' in side:  # dark plastic all along the lower half: ahead of, between and behind the arches
            z1, gap = side['cladding'], self.r + 0.05
            low = self.sill(0) + 0.03
            ahead, behind = self.F - self.bow - 0.03, self.R + self.stern + 0.03
            for f0, f1, z0 in ((self.axles[0] + gap, self.axles[1] - gap, low), (self.axles[1] + gap, ahead, low + 0.09), (behind, self.axles[0] - gap, low + 0.12)):
                if f1 - f0 > 0.05:
                    self.both(a, [(f0, z0), (f1, z0), (f1, z1), (f0, z1)], BLACK, 0.010)
        if 'skirt' in side:  # plastic under the doors and round the arches
            z0, wide = side['skirt']
            f0, f1 = self.axles[0] + self.r + 0.05, self.axles[1] - self.r - 0.05
            self.both(a, [(f0, self.sill(0) + 0.03), (f1, self.sill(0) + 0.03), (f1, z0), (f0, z0)], BLACK, 0.012)
            for ax in self.axles:
                for s, view in ((1, 'left'), (-1, 'right')):
                    rows = []
                    for k in range(23):
                        t = math.pi * (-0.06 + 1.12 * k / 22)
                        row = []
                        for q, out in ((0.040, -0.02), (0.042, 0.016), (0.042 + wide * 0.6, 0.020), (0.042 + wide, 0.004)):
                            p, _n = self.hit(view, ax + (self.r + q) * math.cos(t), max(self.sill(0) + 0.02, self.r + 0.012 + (self.r + q) * math.sin(t)))
                            row.append((p.x + s * out, p.y, p.z) if p else None)
                        if all(row):
                            rows.append(row)
                    a.grid(rows, BLACK, flip=s < 0)
        # front and rear
        for view in ('front', 'rear'):
            for outline, mat, out, twice in self.parts[view]:
                (self.both if twice else self.lay)(*((a, outline, mat, out, 0.07, view) if twice else (a, view, outline, mat, out)))
        for z, view in self.parts['plates']:
            self.lay(a, view, rounded([(-0.26, z - 0.056), (0.26, z - 0.056), (0.26, z + 0.056), (-0.26, z + 0.056)], 0.012, 2), BLACK, 0.014)
            self.lay(a, view, rounded([(-0.25, z - 0.049), (0.25, z - 0.049), (0.25, z + 0.049), (-0.25, z + 0.049)], 0.008, 2), WHITE, 0.018)
            for s in (-1, 1):
                self.lay(a, view, [(s * 0.23 - 0.019, z - 0.049), (s * 0.23 + 0.019, z - 0.049), (s * 0.23 + 0.019, z + 0.049), (s * 0.23 - 0.019, z + 0.049)],
                         'M_Road_Paint_Blue', 0.0195)
        for j in self.parts.get('bonnet', ()):
            self.joint(a, j, 'above')
        # mirrors
        mf, mz = side['mirror']
        cap = self.parts.get('mirror', self.paint)
        for s, view in ((1, 'left'), (-1, 'right')):
            p, _n = self.hit(view, mf, mz)
            a.box((0.10, 0.05, 0.035), (p.x + s * 0.03, p.y, p.z + 0.005), BLACK, bevel=0.012)
            a.box((0.185, 0.095, 0.135), (p.x + s * 0.135, p.y - 0.01, p.z + 0.065), cap, bevel=0.04, seg=3)
            a.box((0.15, 0.008, 0.10), (p.x + s * 0.135, p.y + 0.040, p.z + 0.065), GLASS)
        # wipers, aerial, tail pipe
        base, up = self.parts['screens'][0][1], self.parts['screens'][0][3]
        for x0, x1 in ((0.10, -0.42), (0.55, 0.06)):
            pts = [self.hit('above', x0 + (x1 - x0) * k / 4, base + (up - base) * (0.02 + 0.13 * k / 4))[0] for k in range(5)]
            a.tube([(p.x, p.y, p.z + 0.016) for p in pts], 0.007, BLACK, seg=4)
        ra = self.parts['aerial']
        if ra is not None:
            p, _n = self.hit('above', 0, ra)
            a.tube([(0, p.y, p.z - 0.005), (0, p.y + 0.13, p.z + 0.17)], [0.007, 0.003], BLACK, seg=5)
        if self.parts.get('pipe', True):
            a.cyl(0.024, 0.14, (-w * 0.55, -(self.R + 0.12), self.sill(self.R + 0.2) + 0.012), GREY, axis='y', seg=10)
        a.box((w * 1.5, self.L - 0.9, 0.05), (0, 0, self.sill(0) + 0.0), BLACK)
        if self.extra:
            self.extra(self, a)

    def build(self):
        out = []
        bm, mats, self.skin = self.shell()
        for suffix in ('', '_Body'):
            a = Asset(self.name + suffix, 'Vehicles', BUDGET)
            for i, m in enumerate(mats):
                part, vs = bmesh.new(), {}
                for f in bm.faces:
                    if f.material_index == i:
                        for v in f.verts:
                            if v not in vs:
                                vs[v] = part.verts.new(v.co)
                        part.faces.new([vs[v] for v in f.verts])
                a._add(part, m, None, smooth=True)
            self.details(a)
            if not suffix:
                for f in self.axles:
                    for s in (-1, 1):
                        build_vehicles.wheel(a, self.r, (s * (self.w - 0.115), -f, self.r), s)
            a.collide((self.w * 2, self.L, self.belt(0) - 0.24), (0, 0, (self.belt(0) + 0.24) / 2))
            cab = self.parts['cab']
            a.collide((self.w * 1.6, cab[1] - cab[0], self.h - self.belt(0)), (0, -(cab[0] + cab[1]) / 2, (self.h + self.belt(0)) / 2))
            out.append(a)
        bm.free()
        return out


def ellipse(x, z, rx, rz, n=22, power=2.0):
    p = 2 / power
    return [(x + rx * math.copysign(abs(math.cos(t)) ** p, math.cos(t)), z + rz * math.copysign(abs(math.sin(t)) ** p, math.sin(t)))
            for t in [2 * math.pi * k / n for k in range(n)]]


def slab(x0, z0, x1, z1, r=0.02):
    return rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], r, 4)


def rails(car, a):
    """Two bars along the roof."""
    f0, f1 = car.parts['rails']
    for s in (-1, 1):
        x = s * car.roof(0) * 0.86
        pts = [(x, -(f0 + (f1 - f0) * k / 8)) for k in range(9)]
        zs = [car.hit('above', x, f0 + (f1 - f0) * k / 8)[0].z for k in range(9)]
        a.tube([(x, y, z + (0.0 if k in (0, 8) else 0.045)) for k, ((x, y), z) in enumerate(zip(pts, zs))], 0.014, BLACK, seg=6)


def model(name, paint, size, base, front, r, nose, cowl, head, peak, back, tail, belt, sill, roof, cuts, cab_parts, maker=Car, **kw):
    """A car from its key lines. size: length, width, height; base: wheelbase; front: overhang ahead of the front wheels.
    nose: height of the bonnet's edge; cowl, head: foot and top of the windscreen; peak: the roof's highest point; back: end of the
    roof; tail: foot of the rear window (d, z), d from the nose for the first three and from the tail for the last two.
    belt: height of the waist at the tail and at the nose. roof: half widths of the top, as shares of the car's: tail, back, head, cowl, nose.
    cuts: the side windows, [(lower rear, upper rear, lower front, upper front)] in f; cab_parts: the rest; maker: the class."""
    L, W, H = size
    F, R, w = L / 2, -L / 2, W / 2
    crown = kw.get('crown', 0.025)
    top = [(R, tail[1] - 0.05), (R + tail[0], tail[1]), (R + back[0], back[1]), (F - peak, H - crown), (F - head[0], head[1]), (F - cowl[0], cowl[1]),
           (F - 0.32, nose + (cowl[1] - nose) * 0.42), (F, nose)]
    widths = [(R, roof[0] * w), (R + tail[0], roof[0] * w), (R + back[0], roof[1] * w), (F - head[0], roof[2] * w), (F - cowl[0], roof[3] * w), (F, roof[4] * w)]
    sills = [(R, sill + 0.13), (R + 0.35, sill + 0.03), (R + 0.7, sill), (F - 0.75, sill), (F - 0.3, sill + 0.02), (F, sill + 0.05)]
    t, b = Curve(top, kw.get('top_r', 0.14)), Curve([(R, belt[0]), (F, belt[1])], 0)
    drop = kw.pop('drop', 0.115)
    glass = []
    for f0, f0u, f1, f1u in cuts:
        def up(f):
            return max(b(f) + 0.05, t(f) - drop)
        n = 5
        lower = [(f0 + (f1 - f0) * i / n, b(f0 + (f1 - f0) * i / n) + 0.035) for i in range(n + 1)]
        upper = [(f1u + (f0u - f1u) * i / n, up(f1u + (f0u - f1u) * i / n)) for i in range(n + 1)]
        glass.append(lower + upper)
    lo, hi = glass[0], glass[-1]
    n = len(lo) // 2
    g = 0.024
    surround = [(lo[0][0] - g, lo[0][1] - g), (hi[n - 1][0] + g * 1.6, hi[n - 1][1] - g)]
    for q in reversed(glass):
        surround += [(u, v + g) for u, v in q[n:]]
    surround[-1] = (surround[-1][0] - g, surround[-1][1])
    side = dict(cab_parts['side'], glass=glass, surround=surround)
    side.setdefault('r', 0.03)
    parts = dict(cab_parts, side=side, cab=(R + 0.25, F - cowl[0]))
    axle = F - front
    return maker(name, paint, size, (axle - base, axle), r, top=top, belt=[(R, belt[0]), (F, belt[1])], sill=sills, roof=widths, parts=parts, **kw)


def doors(front, mid, rear, z0, z1, belt, slope=0.0, wheel=None):
    """Joints of the doors: front edge, middle, rear edge (None: a three-door car)."""
    out = [[(front - 0.02, belt(front)), (front, z1), (front - 0.01, z0 + 0.10), (front - 0.10, z0)], [(front - 0.10, z0), ((rear if rear else mid) + 0.12, z0)],
           [(mid + slope, belt(mid)), (mid, z0)]]
    if rear:
        out.append([(rear - 0.03, belt(rear)), (rear + 0.02, z1), (rear + 0.12, z0 + 0.16), (rear + 0.12, z0)])
    else:
        out.pop(1)
        out.append([(front - 0.10, z0), (mid, z0)])
    return out


def level(a, b, L):
    return lambda f: a + (b - a) * (f + L / 2) / L - 0.02


def city_square():
    L, w = 3.686, 0.8215
    y = level(0.985, 0.93, L)
    squircle = ellipse(w * 0.73, 0.735, 0.125, 0.085, power=3.2)
    return model('SM_Car_City_Square', 'M_Paint_White', (L, 1.643, 1.551), 2.30, 0.77, 0.305, 0.86, (0.80, 1.02), (1.50, 1.455), 2.15, (0.22, 1.465), (0.05, 1.02),
                 (0.985, 0.93), 0.21, (0.83, 0.74, 0.74, 0.86, 0.78),
                 [(-1.52, -1.44, -1.08, -1.08), (-1.00, -1.00, -0.18, -0.18), (-0.08, -0.08, 0.92, 0.42)],
                 dict(side=dict(joints=doors(0.86, -0.13, -1.02, 0.30, 0.62, y), handles=[(-0.30, 0.86), (-1.14 + 0.24, 0.87)], mirror=(0.70, 0.985),
                                strip=(-0.80, 0.70, 0.46, 0.56), handle=BLACK),
                      screens=[(0, 1.02, 0, 0.40, 0.66, 0.53, 'above', 0.05), (0, 1.06, 0, 1.40, 0.60, 0.53, 'rear', 0.07)],
                      front=[(squircle, BLACK, 0.005, True), (ellipse(w * 0.76, 0.735, 0.085, 0.060, power=3), WHITE, 0.009, True),
                             (ellipse(w * 0.60, 0.735, 0.028, 0.045, power=3), GREY, 0.009, True),
                             (slab(-0.42, 0.70, 0.42, 0.765, 0.03), BLACK, 0.006, False), (slab(-0.60, 0.345, 0.60, 0.50, 0.06), BLACK, 0.011, False),
                             (ellipse(w * 0.80, 0.41, 0.045, 0.040), WHITE, 0.010, True)],
                      rear=[(rounded([(0.628, 0.80), (0.742, 0.80), (0.728, 1.00), (0.662, 1.25), (0.622, 1.25), (0.640, 1.03)], 0.03), BLACK, 0.006, True),
                            (rounded([(0.645, 0.875), (0.726, 0.875), (0.715, 0.995), (0.672, 1.15), (0.645, 1.15), (0.655, 1.03)], 0.02), RED, 0.010, True),
                            (slab(0.645, 0.815, 0.727, 0.862, 0.012), AMBER, 0.010, True), (slab(-w * 0.80, 0.42, w * 0.80, 0.55, 0.05), BLACK, 0.008, False),
                            (slab(-0.60, 0.575, 0.60, 0.582, 0), TYRE, 0.004, False)],
                      plates=[(0.575, 'front'), (0.74, 'rear')], aerial=0.10, bonnet=[[(-0.60, 1.05), (-0.58, 1.62)], [(0.60, 1.05), (0.58, 1.62)]]),
                 nose_lean=0.03, tail_lean=0.03, roof_r=0.13, flare=0.022, edge=0.09)


def retro():
    L, w = 3.571, 0.8135
    y = level(0.93, 0.86, L)
    return model('SM_Car_Retro', 'M_Paint_Teal', (L, 1.627, 1.488), 2.30, 0.71, 0.293, 0.74, (0.74, 0.955), (1.52, 1.40), 2.0, (0.62, 1.345), (0.09, 0.965),
                 (0.93, 0.86), 0.19, (0.68, 0.66, 0.68, 0.80, 0.52),
                 [(-1.12, -0.86, -0.52, -0.56), (-0.40, -0.46, 0.80, 0.28)],
                 dict(side=dict(joints=doors(0.80, -0.44, None, 0.28, 0.60, y), handles=[(-0.28, 0.80)], mirror=(0.62, 0.915), handle=GREY),
                      screens=[(0, 0.99, 0, 0.30, 0.64, 0.49, 'above', 0.09), (0, 1.01, 0, 1.29, 0.50, 0.42, 'rear', 0.09)],
                      front=[(ellipse(w * 0.70, 0.665, 0.098, 0.098), GREY, 0.005, True), (ellipse(w * 0.70, 0.665, 0.080, 0.080), WHITE, 0.010, True),
                             (ellipse(w * 0.62, 0.445, 0.052, 0.052), GREY, 0.006, True), (ellipse(w * 0.62, 0.445, 0.040, 0.040), WHITE, 0.010, True),
                             (slab(-0.30, 0.625, 0.30, 0.641, 0.006), GREY, 0.009, False), (slab(-0.42, 0.28, 0.42, 0.375, 0.045), BLACK, 0.007, False)],
                      rear=[(slab(w * 0.66, 0.70, w * 0.85, 0.94, 0.05), GREY, 0.005, True), (slab(w * 0.685, 0.72, w * 0.83, 0.92, 0.04), RED, 0.009, True),
                            (slab(-w * 0.70, 0.36, w * 0.70, 0.375, 0.005), GREY, 0.008, False), (ellipse(w * 0.66, 0.44, 0.06, 0.03), WHITE, 0.009, True),
                            (slab(-0.22, 0.83, 0.22, 0.85, 0.008), GREY, 0.012, False)],
                      plates=[(0.50, 'front'), (0.70, 'rear')], aerial=-0.75, bonnet=[[(-0.52, 1.03), (-0.46, 1.50)], [(0.52, 1.03), (0.46, 1.50)]], mirror=GREY),
                 bow=0.30, stern=0.22, nose_lean=0.10, tail_lean=0.09, roof_r=0.20, crown=0.045, flare=0.030, edge=0.13, top_r=0.26)


def chic():
    L, w = 3.842, 0.838
    y = level(0.985, 0.88, L)
    return model('SM_Car_Chic', 'M_Paint_Maroon', (L, 1.676, 1.52), 2.39, 0.77, 0.293, 0.76, (0.82, 0.985), (1.62, 1.425), 2.15, (0.50, 1.40), (0.08, 1.00),
                 (0.985, 0.88), 0.20, (0.72, 0.66, 0.70, 0.82, 0.62),
                 [(-1.30, -1.08, -0.14, -0.12), (-0.05, -0.04, 0.93, 0.36)],
                 dict(side=dict(joints=doors(0.90, -0.09, -0.98, 0.29, 0.62, y), handles=[(-0.26, 0.85)], mirror=(0.74, 0.945), handle=GREY),
                      screens=[(0, 1.05, 0, 0.36, 0.66, 0.51, 'above', 0.07), (0, 1.05, 0, 1.34, 0.50, 0.43, 'rear', 0.08)],
                      front=[(rounded([(w * 0.55, 0.60), (w * 0.88, 0.64), (w * 0.86, 0.80), (w * 0.62, 0.74)], 0.05), GREY, 0.005, True),
                             (ellipse(w * 0.72, 0.692, 0.065, 0.042), WHITE, 0.010, True),
                             (rounded([(-0.20, 0.44), (0.20, 0.44), (0.32, 0.67), (-0.32, 0.67)], 0.05), GREY, 0.005, False),
                             (rounded([(-0.175, 0.46), (0.175, 0.46), (0.29, 0.65), (-0.29, 0.65)], 0.04), BLACK, 0.009, False)]
                      + [(slab(-0.24 - 0.02 * k, 0.50 + 0.045 * k, 0.24 + 0.02 * k, 0.508 + 0.045 * k, 0), GREY, 0.013, False) for k in range(3)]
                      + [(slab(-0.50, 0.28, 0.50, 0.37, 0.04), BLACK, 0.007, False), (ellipse(w * 0.76, 0.36, 0.05, 0.028), WHITE, 0.010, True)],
                      rear=[(rounded([(w * 0.75, 0.70), (w * 0.88, 0.74), (w * 0.85, 0.96), (w * 0.755, 1.09), (w * 0.70, 1.09), (w * 0.74, 0.92)], 0.04), RED, 0.009, True),
                            (slab(-w * 0.66, 0.34, w * 0.66, 0.45, 0.05), BLACK, 0.008, False), (slab(-0.26, 0.845, 0.26, 0.865, 0.008), GREY, 0.012, False)],
                      plates=[(0.40, 'front'), (0.70, 'rear')], aerial=-0.60, bonnet=[[(-0.58, 1.08), (-0.48, 1.62)], [(0.58, 1.08), (0.48, 1.62)]]),
                 bow=0.27, stern=0.20, nose_lean=0.08, tail_lean=0.07, roof_r=0.15, crown=0.035, flare=0.028, edge=0.11, top_r=0.22)


def supermini():
    L, w = 4.088, 0.8765
    y = level(0.985, 0.875, L)
    return model('SM_Car_Supermini', 'M_Paint_Silver', (L, 1.753, 1.499), 2.604, 0.819, 0.311, 0.80, (0.92, 0.985), (1.75, 1.425), 2.4, (0.48, 1.385), (0.10, 1.02),
                 (0.985, 0.875), 0.19, (0.76, 0.68, 0.70, 0.84, 0.72),
                 [(-1.56, -1.34, -1.14, -1.10), (-1.05, -1.02, -0.16, -0.15), (-0.07, -0.06, 0.96, 0.32)],
                 dict(side=dict(joints=doors(0.96, -0.11, -1.02, 0.29, 0.62, y), handles=[(-0.28, 0.845), (-0.88, 0.865)], mirror=(0.76, 0.945)),
                      screens=[(0, 1.08, 0, 0.36, 0.70, 0.54, 'above', 0.06), (0, 1.06, 0, 1.33, 0.58, 0.50, 'rear', 0.06)],
                      front=[(rounded([(w * 0.50, 0.63), (w * 0.89, 0.66), (w * 0.88, 0.79), (w * 0.50, 0.745)], 0.03), BLACK, 0.005, True),
                             (rounded([(w * 0.60, 0.655), (w * 0.76, 0.668), (w * 0.76, 0.745), (w * 0.60, 0.725)], 0.02), WHITE, 0.010, True),
                             (slab(w * 0.51, 0.635, w * 0.575, 0.73, 0.012), WHITE, 0.010, True),
                             (rounded([(-w * 0.49, 0.60), (w * 0.49, 0.60), (w * 0.49, 0.735), (-w * 0.49, 0.735)], 0.02), BLACK, 0.006, False),
                             (slab(-w * 0.46, 0.66, w * 0.46, 0.672, 0), GREY, 0.012, False), (slab(-w * 0.62, 0.315, w * 0.62, 0.43, 0.05), BLACK, 0.010, False),
                             (slab(w * 0.72, 0.33, w * 0.86, 0.41, 0.03), BLACK, 0.007, True), (ellipse(w * 0.79, 0.37, 0.032, 0.028), WHITE, 0.011, True)],
                      rear=[(rounded([(w * 0.60, 0.80), (w * 0.88, 0.83), (w * 0.87, 1.02), (w * 0.62, 0.95)], 0.035), RED, 0.009, True),
                            (rounded([(w * 0.62, 0.815), (w * 0.74, 0.825), (w * 0.74, 0.865), (w * 0.62, 0.855)], 0.01), WHITE, 0.012, True),
                            (slab(-w * 0.74, 0.34, w * 0.74, 0.47, 0.05), BLACK, 0.008, False)],
                      plates=[(0.515, 'front'), (0.76, 'rear')], aerial=-0.95, bonnet=[[(-0.66, 1.14), (-0.62, 1.74)], [(0.66, 1.14), (0.62, 1.74)]]),
                 bow=0.24, stern=0.17, nose_lean=0.06, tail_lean=0.05, roof_r=0.13, flare=0.026, edge=0.08)


def crossover():
    L, w = 4.084, 0.888
    y = level(1.04, 0.96, L)
    return model('SM_Car_Crossover', 'M_Paint_Blue', (L, 1.776, 1.534), 2.557, 0.827, 0.345, 0.93, (0.96, 1.05), (1.72, 1.45), 2.4, (0.42, 1.42), (0.09, 1.07),
                 (1.04, 0.96), 0.25, (0.76, 0.70, 0.71, 0.87, 0.82),
                 [(-1.06, -1.00, -0.18, -0.17), (-0.09, -0.08, 0.90, 0.34)],
                 dict(side=dict(joints=doors(0.92, -0.13, -1.02, 0.42, 0.72, y), handles=[(-0.30, 0.91)], mirror=(0.70, 1.015), skirt=(0.44, 0.075)),
                      screens=[(0, 1.03, 0, 0.36, 0.71, 0.55, 'above', 0.05), (0, 1.11, 0, 1.36, 0.58, 0.51, 'rear', 0.05)],
                      front=[(slab(-w * 0.80, 0.755, w * 0.80, 0.87, 0.03), BLACK, 0.005, False), (slab(w * 0.52, 0.775, w * 0.78, 0.85, 0.02), WHITE, 0.010, True),
                             (slab(-w * 0.46, 0.80, w * 0.46, 0.826, 0.01), GREY, 0.010, False), (slab(-w * 0.80, 0.31, w * 0.80, 0.55, 0.06), BLACK, 0.007, False),
                             (slab(-0.34, 0.31, 0.34, 0.375, 0.02), GREY, 0.012, False), (slab(w * 0.70, 0.46, w * 0.80, 0.52, 0.015), WHITE, 0.011, True)],
                      rear=[(slab(w * 0.56, 0.86, w * 0.88, 1.03, 0.03), BLACK, 0.005, True), (slab(w * 0.60, 0.875, w * 0.86, 0.93, 0.015), RED, 0.010, True),
                            (slab(w * 0.60, 0.965, w * 0.86, 1.015, 0.015), RED, 0.010, True), (slab(-w * 0.82, 0.40, w * 0.82, 0.60, 0.05), BLACK, 0.008, False),
                            (slab(-0.32, 0.41, 0.32, 0.47, 0.02), GREY, 0.012, False)],
                      plates=[(0.65, 'front'), (0.70, 'rear')], aerial=-1.05, rails=(-1.30, 0.10), mirror=BLACK,
                      bonnet=[[(-0.68, 1.10), (-0.68, 1.80)], [(0.68, 1.10), (0.68, 1.80)]]),
                 bow=0.17, stern=0.13, nose_lean=0.05, tail_lean=0.045, roof_r=0.12, flare=0.035, edge=0.075, extra=rails, dark_roof=(-1.72, 0.40))


def offroad():
    L, w = 4.343, 0.902
    y = level(1.10, 1.01, L)
    return model('SM_Car_Offroad', 'M_Paint_Green', (L, 1.804, 1.661), 2.658, 0.85, 0.345, 0.98, (1.02, 1.10), (1.75, 1.555), 2.5, (0.38, 1.54), (0.07, 1.13),
                 (1.10, 1.01), 0.27, (0.80, 0.71, 0.72, 0.88, 0.84),
                 [(-1.68, -1.60, -1.24, -1.22), (-1.12, -1.08, -0.18, -0.17), (-0.09, -0.08, 0.98, 0.45)],
                 dict(side=dict(joints=doors(0.99, -0.13, -1.05, 0.44, 0.76, y), handles=[(-0.30, 0.96), (-0.92, 0.975)], mirror=(0.76, 1.075), skirt=(0.49, 0.085), handle=BLACK),
                      screens=[(0, 1.09, 0, 0.48, 0.73, 0.57, 'above', 0.05), (0, 1.17, 0, 1.47, 0.62, 0.55, 'rear', 0.05)],
                      front=[(slab(-w * 0.86, 0.79, w * 0.86, 0.925, 0.02), BLACK, 0.005, False), (slab(w * 0.56, 0.815, w * 0.72, 0.90, 0.015), WHITE, 0.010, True),
                             (slab(w * 0.75, 0.84, w * 0.84, 0.862, 0.006), WHITE, 0.010, True), (slab(-w * 0.50, 0.845, w * 0.50, 0.87, 0.008), GREY, 0.011, False),
                             (slab(-w * 0.84, 0.37, w * 0.84, 0.60, 0.05), BLACK, 0.010, False), (slab(-0.42, 0.34, 0.42, 0.43, 0.02), GREY, 0.013, False),
                             (ellipse(w * 0.72, 0.50, 0.045, 0.04), WHITE, 0.012, True)],
                      rear=[(slab(w * 0.68, 0.86, w * 0.88, 1.10, 0.03), BLACK, 0.005, True), (slab(w * 0.71, 0.88, w * 0.865, 0.96, 0.015), RED, 0.010, True),
                            (slab(w * 0.71, 1.00, w * 0.865, 1.08, 0.015), RED, 0.010, True), (slab(-w * 0.84, 0.43, w * 0.84, 0.66, 0.05), BLACK, 0.008, False),
                            (slab(-0.40, 0.44, 0.40, 0.52, 0.02), GREY, 0.012, False)],
                      plates=[(0.69, 'front'), (0.80, 'rear')], aerial=-1.20, rails=(-1.50, 0.10), mirror=BLACK,
                      bonnet=[[(-0.70, 1.16), (-0.70, 1.88)], [(0.70, 1.16), (0.70, 1.88)]]),
                 bow=0.15, stern=0.10, nose_lean=0.04, tail_lean=0.03, roof_r=0.11, flare=0.042, edge=0.07, extra=rails)


def old_4x4():
    L, w = 3.38, 0.73
    y = level(0.90, 0.86, L)
    return model('SM_Car_Old_4x4', 'M_Paint_Red', (L, 1.46, 1.445), 2.16, 0.62, 0.285, 0.80, (0.72, 0.905), (1.16, 1.375), 1.8, (0.20, 1.385), (0.04, 0.91),
                 (0.90, 0.86), 0.27, (0.86, 0.80, 0.80, 0.90, 0.92),
                 [(-1.42, -1.37, -0.62, -0.62), (-0.50, -0.50, 0.90, 0.56)],
                 dict(side=dict(joints=doors(0.86, -0.56, None, 0.36, 0.60, y), handles=[(-0.40, 0.80)], mirror=(0.76, 0.915), handle=BLACK, r=0.015, gr=0.02,
                                cladding=0.55),
                      screens=[(0, 0.955, 0, 0.565, 0.60, 0.54, 'above', 0.025), (0, 0.95, 0, 1.33, 0.55, 0.51, 'rear', 0.03)],
                      front=[(slab(-w * 0.88, 0.62, w * 0.88, 0.775, 0.012), BLACK, 0.005, False), (slab(w * 0.54, 0.635, w * 0.84, 0.76, 0.012), GREY, 0.009, True),
                             (slab(w * 0.56, 0.648, w * 0.76, 0.747, 0.010), WHITE, 0.012, True), (slab(w * 0.78, 0.648, w * 0.83, 0.747, 0.008), AMBER, 0.012, True)]
                      + [(slab(-w * 0.50, 0.65 + 0.028 * k, w * 0.50, 0.658 + 0.028 * k, 0), GREY, 0.009, False) for k in range(4)]
                      + [(slab(-w * 0.89, 0.36, w * 0.89, 0.56, 0.02), BLACK, 0.014, False)],
                      rear=[(slab(w * 0.72, 0.64, w * 0.89, 0.86, 0.012), BLACK, 0.005, True), (slab(w * 0.735, 0.655, w * 0.875, 0.745, 0.008), RED, 0.010, True),
                            (slab(w * 0.735, 0.755, w * 0.875, 0.80, 0.008), AMBER, 0.010, True), (slab(w * 0.735, 0.81, w * 0.875, 0.848, 0.008), WHITE, 0.010, True),
                            (slab(-w * 0.89, 0.42, w * 0.89, 0.58, 0.02), BLACK, 0.014, False)],
                      plates=[(0.46, 'front'), (0.71, 'rear')], aerial=0.30, mirror=BLACK, bonnet=[[(-0.60, 1.00), (-0.60, 1.58)], [(0.60, 1.00), (0.60, 1.58)]]),
                 bow=0.045, stern=0.04, nose_lean=0.02, tail_lean=0.015, roof_r=0.055, crown=0.018, flare=0.018, edge=0.035, top_r=0.05, crease=0.004, tuck=0.03, drop=0.13)


MAKERS = (city_square, retro, chic, supermini, crossover, offroad, old_4x4)


def main():
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    draft = 'draft' in words
    nt.reset()
    cars = [m().build() for m in MAKERS]
    for pair in cars:
        for a in pair:
            a.export()
    spots = [(-7.8 + 2.6 * i, 0, 0) for i in range(len(cars))]
    for pair, at in zip(cars, spots):
        pair[0].place(at)
    nt.save('Cars_Turin')
    nt.write_qa('A6_Cars_Turin', [a for pair in cars for a in pair])
    if 'none' in words:
        return
    k, samples = (0.6, 8) if draft else (1.0, 20)

    def shot(name, target, eye, lens, size):
        nt.camera(target, eye, lens)
        nt.render(nt.ART / 'renders' / ('A6_Turin_' + name + '.jpg'), (round(size[0] * k), round(size[1] * k)), samples)
    nt.studio((0, 0, 0.7), (0, -10, 2), 40)
    shot('Front', (-0.4, 0, 0.5), (-5.0, -20.0, 4.4), 38, (1800, 700))
    shot('Back', (0.4, 0, 0.5), (5.0, 20.0, 4.4), 38, (1800, 700))
    shot('Side', (0, 0, 0.75), (-60, 0, 0.9), 400, (900, 420))
    for pair, (x, _y, _z) in zip(cars, spots):
        name = pair[0].name[7:]
        if not words or draft or name in words:
            for o in bpy.context.scene.objects:  # one car at a time
                if o.type == 'MESH' and o.name.startswith('SM_Car'):
                    o.hide_render = not o.name.split('.')[0] == pair[0].name
            shot(name, (x, 0, 0.66), (x - 3.6, -4.9, 1.75), 42, (1000, 620))
            if draft:
                shot(name + '_Rear', (x, 0, 0.66), (x + 3.4, 5.0, 1.75), 42, (1000, 620))


if __name__ == '__main__':
    main()
