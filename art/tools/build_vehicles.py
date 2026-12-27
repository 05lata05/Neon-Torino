"""Vehicles (A6): three city cars of typical Italian street shapes and the GTT city bus.

    blender --background --python art/tools/build_vehicles.py      (or plain Python with bpy)

References looked at: the parked cars in a street photo of Turin (Panoramax, 45.0521 N 7.6754 E), only for the kinds of
car seen (small hatchback, tall small car, compact SUV) and their proportions; photos of GTT buses were not found, so the
bus takes the livery of the tram (yellow lower side, blue roof and front).
Invented details: every shape and measure. No model copies a real one; no brands, logos or readable number plates.

Every car comes three times: complete (parked cars, simple traffic), _Body without wheels and a shared SM_Car_Wheel
(pivot at its centre, outside towards Blender's -X) for driven cars. Pivot: centre of the car on the ground.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

GLASS, TYRE, BLACK, GREY = 'M_Glass_Dark', 'M_Rubber_Black', 'M_Metal_Black', 'M_Metal_Grey'
WHITE, RED = 'M_Light_White', 'M_Light_Red'


class Car:
    """stations, from the rear to the front: (f, sill, belt, top, half width, half width of the top, kind) where f is
    the distance forward from the centre; kind: '' body, 'w' side window from here to the next station, 's' sloping
    glass (rear window, windscreen) from here to the next, 'ws' both."""

    def __init__(self, name, paint, stations, axles, wheel_r, width, trim=False, police=False):
        self.name, self.paint, self.stations, self.axles, self.r = name, paint, stations, axles, wheel_r
        self.w, self.trim, self.police = width, trim, police

    def section(self, st):
        f, sill, belt, top, w, wt, _ = st
        mid = sill + (belt - sill) * 0.55
        return [(0, sill), (w * 0.86, sill), (w * 0.965, sill + 0.09), (w, mid), (w * 0.985, belt - 0.07), (w * 0.955, belt),
                (wt, top - 0.045), (wt * 0.80, top), (0, top + 0.02)]

    def shell(self):
        """The body as a smoothed mesh with wheel arches cut out; returns (bmesh, materials)."""
        mats = [self.paint, GLASS, BLACK]
        bm = bmesh.new()
        rows = []
        for st in self.stations:
            half = self.section(st)
            loop = half + [(-x, z) for x, z in reversed(half[1:-1])]
            rows.append([bm.verts.new((x, -st[0], z)) for x, z in loop])
        n = len(rows[0])
        for i in range(len(rows) - 1):
            kind = self.stations[i][6]
            for k in range(n):
                q = (k + 1) % n
                f = bm.faces.new((rows[i][k], rows[i][q], rows[i + 1][q], rows[i + 1][k]))
                side = k in (5, n - 6)
                roof = k in (6, 7, n - 7, n - 8)
                f.material_index = 1 if ('w' in kind and side) or ('s' in kind and roof) else 2 if k in (0, 1, n - 1, n - 2) else 0
        for row in (rows[0], rows[-1]):
            bm.faces.new(row)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('shell')
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new('shell', me)
        for m in mats:
            me.materials.append(nt.material(m))
        bpy.context.scene.collection.objects.link(ob)
        sub = ob.modifiers.new('s', 'SUBSURF')
        sub.levels = sub.render_levels = 2
        cutters = []
        for f in self.axles:
            c = bmesh.new()
            bmesh.ops.create_cone(c, cap_ends=True, segments=36, radius1=self.r + 0.055, radius2=self.r + 0.055, depth=self.w * 2 + 0.4,
                                  matrix=Matrix.Translation((0, -f, self.r + 0.01)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
            for fc in c.faces:
                fc.material_index = 2
            cm = bpy.data.meshes.new('cut')
            c.to_mesh(cm)
            c.free()
            for m in mats:
                cm.materials.append(nt.material(m))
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
        return res, mats

    def build(self):
        bodies = []
        for suffix in ('', '_Body'):
            a = Asset(self.name + suffix, 'Vehicles', 25000)
            bm, mats = self.shell()
            self.tree = BVHTree.FromBMesh(bm)
            for i, m in enumerate(mats):
                part = bmesh.new()
                vs = {}
                for f in bm.faces:
                    if f.material_index == i:
                        part.faces.new([vs.setdefault(v, None) or vs.__setitem__(v, part.verts.new(v.co)) or vs[v] for v in f.verts])
                a._add(part, m, None, smooth=True)
            self.details(a)
            if not suffix:
                for f in self.axles:
                    for s in (-1, 1):
                        wheel(a, self.r, (s * (self.w - 0.115), -f, self.r), s)
            L = self.stations[-1][0] - self.stations[0][0]
            a.collide((self.w * 2, L, 0.75), (0, 0, 0.6)).collide((self.w * 1.7, L * 0.55, 0.6), (0, L * 0.06, 1.2))
            bm.free()
            bodies.append(a)
        return bodies

    # ---- things laid on the surface ----
    def hit(self, origin, direction):
        p, n, _i, _d = self.tree.ray_cast(Vector(origin), Vector(direction))
        return (p, n) if p else (None, None)

    def patch(self, a, mat, us, vs, where, out=0.006):
        """A small panel that follows the body: where(u, v) gives (origin, direction) of the ray that finds the surface."""
        rows = []
        for v in vs:
            row = []
            for u in us:
                p, n = self.hit(*where(u, v))
                if p is None:
                    return self
                row.append(tuple(p + n * out))
            rows.append(row)
        up = Vector(rows[0][1]) - Vector(rows[0][0])
        side = Vector(rows[1][0]) - Vector(rows[0][0])
        _p, n = self.hit(*where(us[0], vs[0]))
        a.grid(rows, mat, flip=up.cross(side).dot(n) < 0)
        return self

    def line(self, a, pts, where, r=0.004, mat=TYRE):
        found = [self.hit(*where(u, v))[0] for u, v in pts]
        if all(found):
            a.tube([tuple(p) for p in found], r, mat, seg=4)

    def details(self, a):
        F, R = self.stations[-1][0], self.stations[0][0]
        w = self.w
        front, rear = (lambda u, v: ((u, -F - 2, v), (0, 1, 0))), (lambda u, v: ((u, -R + 2, v), (0, -1, 0)))
        hood = self.stations[-2][3]
        belt = self.stations[1][2]  # of the tail

        def span(p, q, n):
            return [p + (q - p) * i / n for i in range(n + 1)]
        # front: lights, grille, lower intake, plate
        for s in (-1, 1):
            # headlight: dark housing flush with the body, a bright lens inside it
            self.patch(a, BLACK, span(s * w * 0.50, s * w * 0.86, 8), span(hood - 0.20, hood - 0.09, 4), front, 0.005)
            self.patch(a, WHITE, span(s * w * 0.54, s * w * 0.68, 4), span(hood - 0.185, hood - 0.105, 3), front, 0.009)
            self.patch(a, GREY, span(s * w * 0.71, s * w * 0.83, 4), span(hood - 0.185, hood - 0.105, 3), front, 0.009)
            self.patch(a, WHITE, span(s * w * 0.62, s * w * 0.76, 3), span(0.30, 0.36, 2), front, 0.012)
            self.patch(a, RED, span(s * w * 0.60, s * w * 0.82, 5), span(belt - 0.20, belt - 0.03, 4), rear, 0.016)
            self.patch(a, WHITE, span(s * w * 0.62, s * w * 0.76, 3), span(belt - 0.255, belt - 0.21, 2), rear, 0.016)
        self.patch(a, BLACK, span(-w * 0.44, w * 0.44, 8), span(hood - 0.21, hood - 0.13, 2), front, 0.006)
        self.patch(a, BLACK, span(-w * 0.58, w * 0.58, 8), span(0.27, 0.43, 3), front, 0.007)
        self.patch(a, 'M_Light_White',  # plate: not a paint, those change with the car
                    span(-0.26, 0.26, 4), span(0.45, 0.56, 2), front, 0.018)
        self.patch(a, 'M_Light_White',  # plate: not a paint, those change with the car
                    span(-0.26, 0.26, 4), span(0.62, 0.73, 2), rear, 0.016)
        self.patch(a, BLACK, span(-w * 0.72, w * 0.72, 8), span(0.33, 0.46, 3), rear, 0.020)
        # sides: door joints, handles, sills, mirrors
        cab = [st[0] for st in self.stations if 'w' in st[6]]
        lo, hi = min(cab), max(cab) + 0.35
        mid = (lo + hi) / 2 + 0.02
        belt = self.stations[len(self.stations) // 2][2]
        for s in (-1, 1):
            side = lambda u, v, s=s: ((s * 3, -u, v), (-s, 0, 0))  # noqa: E731
            for f, tilt in ((lo + 0.10, 0.10), (mid, 0.0), (hi - 0.02, 0.05)):
                self.line(a, [(f + tilt * (v - 0.4), v) for v in span(0.36, belt - 0.03, 6)], side)
            self.line(a, [(f, 0.36) for f in span(lo + 0.10, hi - 0.03, 8)], side)
            self.line(a, [(f, belt - 0.012) for f in span(lo - 0.2, hi + 0.1, 10)], side, 0.007, BLACK)
            for f in (mid - 0.16, lo + 0.26):
                p, n = self.hit(*side(f, belt - 0.13))
                if p:
                    a.box((0.03, 0.17, 0.028), tuple(p + n * 0.012), self.paint, bevel=0.01, seg=2)
            if self.trim:
                self.patch(a, BLACK, span(self.axles[0] + self.r + 0.10, self.axles[1] - self.r - 0.10, 8), span(0.30, 0.42, 3), side, 0.012)
                for ax in self.axles:  # plastic arches
                    ring = []
                    for k in range(17):
                        t = math.pi * (0.02 + 0.96 * k / 16)
                        p, _n = self.hit(*side(ax + (self.r + 0.085) * math.cos(t), self.r + 0.01 + (self.r + 0.085) * math.sin(t)))
                        if p:
                            ring.append(tuple(p))
                    if len(ring) > 3:
                        a.tube(ring, 0.035, BLACK, seg=6)
            p, _n = self.hit(*side(hi - 0.10, belt + 0.03))
            if p:
                a.box((0.17, 0.09, 0.12), (p.x + s * 0.11, p.y - 0.02, p.z + 0.06), self.paint, bevel=0.03, seg=2)
                a.box((0.14, 0.01, 0.09), (p.x + s * 0.11, p.y + 0.028, p.z + 0.06), GLASS)
                a.box((0.08, 0.04, 0.03), (p.x + s * 0.02, p.y - 0.02, p.z + 0.02), BLACK)
            if self.police:  # white band along the doors
                self.patch(a, 'M_Light_White', span(self.axles[0] + self.r + 0.09, self.axles[1] - self.r - 0.09, 16), span(0.50, 0.66, 3), side, 0.008)
        if self.police:  # light bar on the roof
            z = max(st[3] for st in self.stations) + 0.015
            y = -(mid + 0.02)
            for s in (-1, 1):
                a.box((0.05, 0.10, 0.06), (s * 0.36, y, z + 0.02), BLACK, bevel=0.01)
                a.box((0.40, 0.20, 0.085), (s * 0.30, y, z + 0.085), 'M_Light_Blue', bevel=0.03, seg=2)
            a.box((0.20, 0.20, 0.08), (0, y, z + 0.085), 'M_Light_White', bevel=0.02, seg=2)
        # wipers and aerial
        ws = [i for i, st in enumerate(self.stations) if 's' in st[6]][-1]
        base = self.stations[ws + 1]
        down = lambda u, v: ((u, -v, 3), (0, 0, -1))  # noqa: E731
        for x in (-0.05, 0.45):
            self.line(a, [(x, base[0] - 0.03), (x - 0.25, base[0] - 0.13), (x - 0.5, base[0] - 0.19)], down, 0.008)
        top = max(self.stations, key=lambda st: st[3])
        a.tube([(0, -(R + 0.55), top[3] - 0.0), (0, -(R + 0.40), top[3] + 0.16)], 0.006, BLACK, seg=5)


def wheel(a, r, at, s):
    """Tyre and ten-spoke rim; s = 1: outside towards +X."""
    x, y, z = at
    prof = [(r * 0.66, -0.095), (r * 0.90, -0.10), (r * 0.985, -0.08), (r, -0.05), (r, 0.05), (r * 0.985, 0.08), (r * 0.90, 0.10), (r * 0.66, 0.095)]
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y')

    def turn(profile, mat, seg=28):
        t = Asset('tmp', 'none', 0)
        t.lathe(profile, (0, 0, 0), 'M_Rubber_Black', seg=seg)
        t.bm.normal_update()
        b = t.bm.copy()
        a._add(b, mat, m, uv='box')
    turn(prof, TYRE)
    turn([(r * 0.60, 0.02), (r * 0.60, 0.08), (r * 0.68, 0.097), (r * 0.66, 0.085)], GREY)
    turn([(0.0, 0.015), (r * 0.62, 0.015)], BLACK, 20)
    turn([(r * 0.19, 0.02), (r * 0.17, 0.085), (0.0, 0.09)], GREY, 14)
    for k in range(5):
        for d in (-0.13, 0.13):
            t = 2 * math.pi * k / 5 + d
            c = 0.39 * r
            a.box((0.028, 0.032, r * 0.50), (x + s * 0.068, y + c * math.sin(t), z + c * math.cos(t)), GREY, rot=(-math.degrees(t), 0, 0), bevel=0.006)


def shared_wheel():
    a = Asset('SM_Car_Wheel', 'Vehicles', 3000, collision=False)
    wheel(a, 0.30, (0, 0, 0), -1)
    return a


# (f, sill, belt, top, half width, half width of the top, kind)
CARS = [
    # small hatchback, 3.95 m
    Car('SM_Car_Hatchback', 'M_Paint_Silver', [
        (-1.97, 0.34, 0.80, 0.84, 0.66, 0.60, ''), (-1.93, 0.27, 0.86, 0.95, 0.76, 0.64, 's'), (-1.66, 0.22, 0.90, 1.36, 0.81, 0.56, ''),
        (-1.50, 0.20, 0.90, 1.43, 0.825, 0.565, ''), (-1.42, 0.20, 0.90, 1.445, 0.83, 0.57, 'w'), (-0.62, 0.19, 0.89, 1.475, 0.84, 0.58, 'w'),
        (-0.20, 0.19, 0.88, 1.475, 0.84, 0.58, ''), (-0.12, 0.19, 0.88, 1.47, 0.84, 0.58, 'w'), (0.18, 0.19, 0.875, 1.445, 0.84, 0.57, 'w'),
        (0.36, 0.19, 0.87, 1.40, 0.84, 0.56, 'ws'), (0.80, 0.19, 0.86, 1.12, 0.84, 0.62, 's'), (1.10, 0.20, 0.84, 0.94, 0.835, 0.70, ''),
        (1.22, 0.20, 0.83, 0.905, 0.83, 0.72, ''), (1.62, 0.21, 0.76, 0.83, 0.80, 0.68, ''), (1.88, 0.23, 0.66, 0.73, 0.72, 0.60, ''),
        (1.97, 0.30, 0.55, 0.60, 0.60, 0.50, '')], (-1.24, 1.24), 0.30, 0.84),
    # tall small car, 3.65 m: upright and boxy
    Car('SM_Car_City_Tall', 'M_Paint_White', [
        (-1.82, 0.36, 0.86, 0.92, 0.68, 0.62, ''), (-1.80, 0.28, 0.93, 1.02, 0.76, 0.66, 's'), (-1.66, 0.22, 0.95, 1.47, 0.79, 0.60, ''),
        (-1.54, 0.21, 0.95, 1.53, 0.795, 0.605, ''), (-1.46, 0.21, 0.95, 1.54, 0.80, 0.61, 'w'), (-0.90, 0.20, 0.94, 1.55, 0.80, 0.615, 'w'),
        (-0.40, 0.20, 0.93, 1.55, 0.80, 0.615, ''), (-0.32, 0.20, 0.93, 1.55, 0.80, 0.615, 'w'), (0.12, 0.20, 0.92, 1.53, 0.80, 0.61, 'w'),
        (0.36, 0.20, 0.91, 1.47, 0.80, 0.60, 'ws'), (0.78, 0.20, 0.90, 1.17, 0.80, 0.63, 's'), (0.98, 0.21, 0.89, 1.02, 0.795, 0.68, ''),
        (1.10, 0.21, 0.88, 0.985, 0.79, 0.69, ''), (1.54, 0.22, 0.84, 0.92, 0.77, 0.67, ''), (1.76, 0.25, 0.74, 0.82, 0.72, 0.62, ''),
        (1.83, 0.31, 0.60, 0.66, 0.62, 0.54, '')], (-1.15, 1.17), 0.29, 0.80),
    # compact SUV, 4.2 m, plastic arches
    Car('SM_Car_SUV', 'M_Paint_Blue', [
        (-2.10, 0.44, 0.92, 0.98, 0.72, 0.66, ''), (-2.06, 0.36, 1.00, 1.09, 0.83, 0.70, 's'), (-1.80, 0.30, 1.03, 1.50, 0.885, 0.62, ''),
        (-1.64, 0.28, 1.03, 1.57, 0.895, 0.625, ''), (-1.55, 0.28, 1.03, 1.585, 0.90, 0.63, 'w'), (-0.75, 0.27, 1.01, 1.615, 0.905, 0.64, 'w'),
        (-0.26, 0.27, 1.00, 1.615, 0.905, 0.64, ''), (-0.17, 0.27, 1.00, 1.61, 0.905, 0.64, 'w'), (0.16, 0.27, 0.99, 1.59, 0.905, 0.63, 'w'),
        (0.36, 0.27, 0.985, 1.54, 0.905, 0.62, 'ws'), (0.80, 0.27, 0.975, 1.25, 0.905, 0.68, 's'), (1.08, 0.28, 0.965, 1.08, 0.90, 0.77, ''),
        (1.20, 0.28, 0.96, 1.05, 0.895, 0.78, ''), (1.74, 0.30, 0.90, 0.98, 0.87, 0.76, ''), (2.02, 0.32, 0.78, 0.87, 0.80, 0.68, ''),
        (2.10, 0.40, 0.62, 0.70, 0.68, 0.58, '')], (-1.30, 1.32), 0.335, 0.905, trim=True),
]
# generic police car: the hatchback in light blue with a white band and a light bar, no emblems or lettering
CARS.append(Car('SM_Car_Police', 'M_Paint_Police', CARS[0].stations, CARS[0].axles, CARS[0].r, CARS[0].w, police=True))


def bus(wheels=True):
    """GTT city bus, 12 m, low floor, three double doors on its right side (Blender -X)."""
    a = Asset('SM_GTT_Bus' + ('' if wheels else '_Body'), 'Vehicles', 40000)
    L, W, H = 12.0, 2.55, 3.05
    Y, B = 'M_GTT_Yellow', 'M_GTT_Blue'
    hw = W / 2
    prof = [(0.32, hw - 0.06), (0.50, hw), (1.15, hw), (2.55, hw - 0.03), (2.78, hw - 0.09), (2.96, hw - 0.28), (3.02, hw - 0.6), (H, 0.0)]

    def half(z):
        for (z0, w0), (z1, w1) in zip(prof, prof[1:]):
            if z <= z1:
                return w0 + (w1 - w0) * max(0, z - z0) / (z1 - z0)
        return 0

    def panel(s, f0, f1, z0, z1, mat, out=0.0, step=1.0):
        zs = [z0] + [z for z, _ in prof if z0 + 1e-6 < z < z1 - 1e-6] + [z1]
        n = max(1, round((f1 - f0) / step))
        rows = [[(s * (half(z) + out), -(f0 + (f1 - f0) * i / n), z) for i in range(n + 1)] for z in zs]
        a.grid(rows, mat, flip=s > 0)
    r, axles = 0.48, (-3.05, 2.95)
    end, f0, f1 = 0.35, -L / 2 + 0.35, L / 2 - 0.35
    doors = (4.55, -0.05, -4.55)
    # sides, split at the wheel arches and (right side) at the doors
    for s in (-1, 1):
        cuts = [(x - r - 0.10, x + r + 0.10) for x in axles]
        solid = cuts + ([(d - 0.62, d + 0.62) for d in doors] if s < 0 else [])
        marks = sorted({f0, f1, *[c for q in solid for c in q]})
        for p, q in zip(marks, marks[1:]):
            m = (p + q) / 2
            is_arch = any(x < m < y for x, y in cuts)
            is_door = s < 0 and any(d - 0.62 < m < d + 0.62 for d in doors)
            if is_door:
                panel(s, p, q, 0.36, 2.42, BLACK, -0.04)
                for e in (0, 1):
                    c0 = p + 0.03 + e * 0.59
                    panel(s, c0 + 0.03, c0 + 0.55, 0.46, 2.34, GLASS, -0.03)
                    panel(s, c0 + 0.55, c0 + 0.57, 0.36, 2.40, TYRE, -0.02)
                panel(s, p, q, 2.42, 2.55, BLACK)
                for e in (p, q):  # jambs: the doors lie a little inside the skin
                    a.box((0.09, 0.03, 2.12), (s * (hw - 0.055), -e, 1.42), BLACK)
            else:
                if is_arch:
                    c, n = m, 14
                    pts = [(c + (r + 0.09) * math.cos(math.pi * k / n), 0.48 + (r + 0.09) * math.sin(math.pi * k / n)) for k in range(n + 1)]
                    for (fa, za), (fb, zb) in zip(pts, pts[1:]):  # the panel above the arch
                        a.quad([(s * hw, -fa, za), (s * hw, -fb, zb), (s * hw, -fb, 1.15), (s * hw, -fa, 1.15)][::s], Y)
                        a.quad([(s * hw, -fa, za), (s * hw, -fb, zb), (s * (hw - 0.45), -fb, zb), (s * (hw - 0.45), -fa, za)][::-s], BLACK)
                    a.box((0.02, 2 * r + 0.2, 1.0), (s * (hw - 0.45), -c, 0.7), BLACK)
                else:
                    panel(s, p, q, 0.32, 1.15, Y)
                panel(s, p, q, 1.15, 2.55, GLASS)
        for f in [f0 + (f1 - f0) * k / 8 for k in range(1, 8)]:
            if s > 0 or all(abs(f - d) > 0.7 for d in doors):
                panel(s, f - 0.012, f + 0.012, 1.15, 2.55, TYRE, 0.004)
        panel(s, f0, f1, 2.12, 2.135, TYRE, 0.003)
        panel(s, f0, f1, 2.55, H, B)
        panel(s, f0, f1, 1.135, 1.16, TYRE, 0.004)
    # rounded front and back
    for g, base in ((1, f1), (-1, -f0)):
        n = 2.8
        cols = [math.pi * k / 28 for k in range(29)]
        zs = [0.32, 0.50, 0.72, 0.95, 1.15] + [1.15 + 1.4 * k / 7 for k in range(1, 8)] + [2.66, 2.78, 2.90, 2.96, 3.0, 3.02, H]

        def p(t, z):
            c, q = math.cos(t), math.sin(t)
            lean = 0.10 * max(0, z - 1.15) / 1.9 if g > 0 else 0.04 * max(0, z - 1.15) / 1.9
            f = base + (end - lean) * abs(q) ** (2 / n)
            return (math.copysign(abs(c) ** (2 / n), c) * half(z), -g * f, z)
        for za, zb in zip(zs, zs[1:]):
            for ta, tb in zip(cols, cols[1:]):
                z, e = (za + zb) / 2, min(ta, math.pi - tb)
                if g > 0:
                    mat = GLASS if z > 1.15 and z < 2.78 and e > 0.30 else BLACK if 0.72 < z < 1.15 and e > 0.45 else B if z > 1.15 else (B if e > 0.22 else Y)
                else:
                    mat = GLASS if 1.5 < z < 2.55 and e > 0.40 else B if z > 1.15 else Y
                q = [p(ta, za), p(tb, za), p(tb, zb), p(ta, zb)]
                a.quad(q if g < 0 else q[::-1], mat, smooth=True)
        for s in (-1, 1):
            def on(t, z, s=s):
                x, y, h = p(t if s > 0 else math.pi - t, z)
                return (x * 1.004, y - g * 0.014, h)
            for k in range(4):
                t0 = 0.50 + 0.07 * k
                z0, z1, mat = (0.80, 0.98, WHITE) if g > 0 else (0.62, 1.05, RED)
                q = [on(t0, z0), on(t0 + 0.066, z0), on(t0 + 0.066, z1), on(t0, z1)]
                a.quad(q if (s > 0) != (g > 0) else q[::-1], mat)
        z0, z1 = (2.50, 2.76) if g > 0 else (2.60, 2.80)
        ts = [math.pi / 2 - 0.55 + 1.1 * k / 8 for k in range(9)]
        for k, (ta, tb) in enumerate(zip(ts, ts[1:])):
            q = [(x, y - g * 0.016, z) for x, y, z in (p(ta, z0), p(tb, z0), p(tb, z1), p(ta, z1))]
            a.quad(q if g < 0 else q[::-1], 'M_Display')
        a.box((0.52, 0.02, 0.11), (0, -g * (base + end + 0.012), 0.55), 'M_Paint_White')
    for s in (-1, 1):  # mirrors on long arms, wipers
        a.tube([(s * 1.1, -(L / 2 - 0.22), 2.62), (s * 1.32, -(L / 2 + 0.10), 2.66), (s * 1.38, -(L / 2 + 0.16), 2.45)], 0.022, BLACK, seg=6)
        a.box((0.20, 0.10, 0.42), (s * 1.38, -(L / 2 + 0.16), 2.20), BLACK, bevel=0.04, seg=2)
        a.tube([(s * 0.15, -(L / 2 + 0.005), 1.20), (s * 0.70, -(L / 2 - 0.02), 1.62)], 0.012, BLACK, seg=5)
    # underbody, roof units, wheels
    a.box((W - 0.3, L - 0.8, 0.12), (0, 0, 0.36), BLACK)
    for f, ln in ((3.2, 2.2), (-0.6, 2.6), (-3.9, 2.4)):
        a.box((1.7, ln, 0.24), (0, -f, H + 0.09), B, bevel=0.05, seg=2)
        a.box((1.3, ln - 0.5, 0.03), (0, -f, H + 0.22), GREY, bevel=0.01)
    for f in axles if wheels else ():
        for s in (-1, 1):
            wheel(a, r, (s * (hw - 0.17), -f, r), s)
    return a.collide((W, L, 2.9), (0, 0, 1.6))


def main():
    nt.reset()
    built = [c.build() for c in CARS]
    b, bare, w = bus(), bus(wheels=False), shared_wheel()
    for a in [x for pair in built for x in pair] + [b, bare, w]:
        a.export()
    built[0][0].place((-3.1, 0, 0))
    built[1][0].place((0, 0, 0))
    built[2][0].place((3.2, 0, 0))
    built[3][0].place((6.4, 0, 0))
    nt.studio((1.7, 0, 0.7), (-4.6, -10.2, 2.3), 42)
    nt.render(nt.ART / 'renders' / 'A6_Cars.jpg', (1500, 750), 20)
    nt.camera((0.1, 0, 0.7), (6.2, 8.4, 2.3), 42)
    nt.render(nt.ART / 'renders' / 'A6_Cars_Back.jpg', (1300, 650), 16)
    b.place((-14, 0, 0))
    nt.camera((-14, 0, 1.5), (-22.5, -12.5, 2.4), 36)
    nt.render(nt.ART / 'renders' / 'A6_Bus.jpg', (1400, 800), 20)
    nt.save('Vehicles')
    nt.write_qa('A6', [x for pair in built for x in pair] + [b, bare, w])


if __name__ == '__main__':
    main()
