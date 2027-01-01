"""The sports car (A6): an invented Italian low coupe with two seats, made with the car maker of build_cars_turin.py.

    blender --background --python art/tools/build_car_sport.py     (`-- none`: only the files; `-- draft`: small pictures; `-- Side`: only that one)

    SM_Car_Sport        complete, for the parked cars: wheels, dark glasses like the others, nothing inside
    SM_Car_Sport_Body   the one that drives: no wheels, windows really open, seats, dashboard, steering wheel
    SM_Car_Sport_Glass  its see-through panes, same pivot: apart because Nanite draws no see-through material

Everything is invented: shape, measures (4.35 x 1.88 x 1.23 m, wheelbase 2.62: what two-seat coupes of this size have in common),
lamps, inside, colours. It copies no real car and carries no brand, badge, name or readable plate.
Same contract as the other cars: the paint is the first slot, wheels = SM_Car_Wheel scaled to the radius, pivot in the middle on the
ground, front towards Blender's -Y, the driver on the left.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import build_cars_turin as cars  # noqa: E402
import build_vehicles  # noqa: E402
import nt_art as nt  # noqa: E402
from build_bus import CLEAR, clear_glass  # noqa: E402
from build_cars_turin import AMBER, BLACK, GREY, RED, TYRE, WHITE, level, model, rounded, slab  # noqa: E402
from nt_art import Asset  # noqa: E402

TRIM, LINING, CLOTH, LEATHER, DARK, DISPLAY = 'M_Panel_Dark', 'M_Cloth_Beige', 'M_Cloth_Black', 'M_Leather_Brown', 'M_Glass_Dark', 'M_Display'
FLOOR, SHELF, BACK = 0.20, 0.79, -0.86  # of the cabin: floor, shelf under the rear window, f where one becomes the other
SEAT = 0.37  # middle of the seats, to the side
EYE = (-0.36, -SEAT, 1.02)  # of the driver: forward, to the right, up


def grow(outline, d):
    """The outline moved outwards by d."""
    n = len(outline)
    area = sum(outline[i - 1][0] * outline[i][1] - outline[i][0] * outline[i - 1][1] for i in range(n))
    out = []
    for i, p in enumerate(outline):
        a, b = Vector(p) - Vector(outline[i - 1]), Vector(outline[(i + 1) % n]) - Vector(p)
        t = (a.normalized() + b.normalized()).normalized() if a.length > 1e-7 and b.length > 1e-7 else (a + b).normalized()
        out.append((p[0] + t.y * math.copysign(d, area), p[1] - t.x * math.copysign(d, area)))
    return out


class Sport(cars.Car):
    see_through = False

    def half(self, f, inset=0.0):
        """Wings that rise over the wheels and doors that are drawn in between them."""
        b, s = min(self.belt(f), self.top(f) - 0.012), self.sill(f)
        out = []
        for x, z in super().half(f, inset):
            over = math.exp(-((x / self.w - 0.80) / 0.17) ** 2) * min(1, max(0, (z - b + 0.16) / 0.12))
            z += over * (0.046 * math.exp(-((f - self.axles[0]) / 0.46) ** 2) + 0.036 * math.exp(-((f - self.axles[1]) / 0.42) ** 2))
            h = (z - s) / max(0.01, b - s)
            if 0 < h < 1 and x > self.w * 0.7:
                x -= 0.026 * math.sin(math.pi * h) ** 2 * math.exp(-((f + 0.05) / 0.52) ** 4)
            if h > 0.5 and x > self.w * 0.7:  # the wings cover the tyres
                near = max(math.exp(-((f - ax) / 0.56) ** 4) for ax in self.axles)
                x = min(self.w, x + 0.062 * near * min(1, (h - 0.5) / 0.15) * max(0, 1 - max(0, h - 1) / 0.25))
            out.append((x, z))
        return out

    # ---- the cabin: a room cut out of the solid body, then the windows ----
    def outlines(self):
        """[(view, outline)] of the windows."""
        side = self.parts['side']
        out = [(view, rounded(g, side.get('gr', 0.03))) for g in side['glass'] for view in ('left', 'right')]
        for u0, v0, u1, v1, hw0, hw1, view, r in self.parts['screens']:
            out.append((view, rounded([(-hw0, v0), (hw0, v0), (hw1, v1), (-hw1, v1)], r)))
        return out

    def room(self):
        bm = bmesh.new()
        rows = []
        fs = [-1.86, -1.70, -1.50, -1.30, -1.10, -0.96, BACK - 0.005, BACK] + [BACK + (0.90 - BACK) * k / 16 for k in range(1, 17)]
        for f in fs:
            low, wide = (FLOOR, 2.0) if f >= BACK else (SHELF, 0.60)
            half = []
            for x, z in self.half(f):
                half.append((min(max(0.0, x - 0.05), wide), max(low, z - 0.042)))
            loop = half + [(-x, z) for x, z in reversed(half[1:-1])]
            rows.append([bm.verts.new((x, -f, z)) for x, z in loop])
        n = len(rows[0])
        for a, b in zip(rows, rows[1:]):
            for k in range(n):
                bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return bm

    def hole(self, view, outline):
        """A prism through the skin, as far as the room."""
        put = {'left': lambda u, v, d: (d, -u, v), 'right': lambda u, v, d: (-d, -u, v), 'above': lambda u, v, d: (u, -v, d)}[view]
        d0, d1 = (0.30, 1.4) if view != 'above' else (0.815, 1.6)
        bm = bmesh.new()
        lo, hi = ([bm.verts.new(put(u, v, d)) for u, v in outline] for d in (d0, d1))
        bm.faces.new(lo)
        bm.faces.new(hi[::-1])
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            bm.faces.new((lo[j], lo[i], hi[i], hi[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return bm

    def opened(self, bm, mats):
        """The body with the room and the windows cut out."""
        mats = mats + [LINING, TYRE]

        def thing(b, index=None):
            for f in b.faces if index is not None else ():
                f.material_index = index
            me = bpy.data.meshes.new('cut')
            b.to_mesh(me)
            for m in mats:
                me.materials.append(nt.material(m))
            ob = bpy.data.objects.new('cut', me)
            bpy.context.scene.collection.objects.link(ob)
            return ob
        ob = thing(bm)
        cutters = [thing(self.room(), 2)] + [thing(self.hole(*w), 3) for w in self.outlines()]
        for c in cutters:
            b = ob.modifiers.new('b', 'BOOLEAN')
            b.operation, b.object, b.solver = 'DIFFERENCE', c, 'EXACT'
        deps = bpy.context.evaluated_depsgraph_get()
        out = bmesh.new()
        out.from_mesh(bpy.data.meshes.new_from_object(ob.evaluated_get(deps), depsgraph=deps))
        for o in [ob] + cutters:
            bpy.data.objects.remove(o)
        return out, mats

    def band(self, a, view, inner, outer, mat, out=0.004):
        """A strip on the skin between two outlines with the same number of points."""
        rows = []
        for line in (inner, outer):
            row = []
            for u, v in line:
                p, n = self.hit(view, u, v)
                away = Vector(self.VIEWS[view](0, 0)[1])
                row.append(tuple(p + (n if n.dot(away) < 0 else -n) * out))
            rows.append(row)
        p, q, r = Vector(rows[0][0]), Vector(rows[0][1]), Vector(rows[1][0])
        flip = (q - p).cross(r - p).dot(Vector(self.VIEWS[view](0, 0)[1])) > 0
        a.grid(rows, mat, close_u=True, flip=flip)

    def windows(self, a):
        if not self.see_through:
            return super().windows(a)
        for view, o in self.outlines():
            self.band(a, view, grow(o, -0.006), grow(o, 0.020), BLACK)
            self.lay(self.glass, view, grow(o, 0.004), CLEAR, -0.004, 0.06)

    def build(self):
        bm, mats, self.skin = self.shell()
        self.glass = Asset(self.name + '_Glass', 'Vehicles', 3000, collision=False)
        out = []
        for suffix, budget in (('', cars.BUDGET), ('_Body', 40000)):
            a = Asset(self.name + suffix, 'Vehicles', budget)
            self.see_through = bool(suffix)
            skin, slots = self.opened(bm, mats) if suffix else (bm, mats)
            for i, m in enumerate(slots):
                part, vs = bmesh.new(), {}
                for f in skin.faces:
                    if f.material_index == i:
                        for v in f.verts:
                            if v not in vs:
                                vs[v] = part.verts.new(v.co)
                        part.faces.new([vs[v] for v in f.verts])
                a._add(part, m, None, smooth=True)
            self.details(a)
            if suffix:
                inside(a)
            else:
                for f in self.axles:
                    for s in (-1, 1):
                        build_vehicles.wheel(a, self.r, (s * (self.w - 0.115), -f, self.r), s)
            a.collide((self.w * 2, self.L, self.belt(0) - 0.24), (0, 0, (self.belt(0) + 0.24) / 2))
            cab = self.parts['cab']
            a.collide((self.w * 1.6, cab[1] - cab[0], self.h - self.belt(0)), (0, -(cab[0] + cab[1]) / 2, (self.h + self.belt(0)) / 2))
            out.append(a)
        return out + [self.glass]


def inside(a):
    def box(f, r, z, size, mat, tilt=0.0, bevel=0.0, seg=3, turn=0.0):
        """size: along f, to the side, up; tilt: degrees, the top goes back."""
        a.box((size[1], size[0], size[2]), (-r, -f, z), mat, rot=(-tilt, 0, turn), bevel=bevel, seg=seg)
    for s in (-1, 1):  # seats: a shell, leather in the middle, raised edges
        r = s * SEAT
        box(-0.30, r, 0.265, (0.50, 0.47, 0.10), CLOTH, 6, 0.03)
        box(-0.27, r, 0.315, (0.48, 0.29, 0.09), LEATHER, 6, 0.035)
        box(-0.645, r, 0.60, (0.10, 0.47, 0.60), CLOTH, 20, 0.04)
        box(-0.600, r, 0.60, (0.10, 0.28, 0.56), LEATHER, 20, 0.04)
        box(-0.745, r, 0.93, (0.085, 0.27, 0.17), CLOTH, 14, 0.035)
        box(-0.705, r, 0.93, (0.03, 0.19, 0.11), LEATHER, 14, 0.012)
        for e in (-1, 1):
            box(-0.28, r + e * 0.195, 0.335, (0.46, 0.085, 0.13), CLOTH, 6, 0.035)
            box(-0.585, r + e * 0.195, 0.60, (0.15, 0.085, 0.46), CLOTH, 20, 0.035)
        for k in range(4):  # stitched lines
            box(-0.40 + 0.09 * k, r, 0.349 + 0.0095 * k, (0.008, 0.27, 0.012), CLOTH, 6)
        a.tube([(-(r - 0.10), 0.752, 0.86), (-(r - 0.13), 0.70, 0.55), (-(r + 0.16), 0.58, 0.36)], 0.011, TYRE, seg=5)
        # door: armrest, handle, pocket
        box(0.02, s * 0.795, 0.60, (0.62, 0.09, 0.055), LEATHER, 0, 0.022)
        box(0.05, s * 0.825, 0.73, (0.80, 0.03, 0.10), CLOTH, 0, 0.012)
        box(0.30, s * 0.785, 0.675, (0.13, 0.02, 0.025), GREY, 0, 0.008, 2)
        a.cyl(0.075, 0.012, (-s * 0.828, -0.44, 0.40), BLACK, axis='x', seg=20)
    # dashboard: one wing from door to door
    wing = [(0.885, 0.80), (0.74, 0.835), (0.58, 0.838), (0.50, 0.815), (0.465, 0.765), (0.475, 0.72), (0.53, 0.685), (0.60, 0.56), (0.70, 0.47), (0.885, 0.44)]
    a.prism([(-f, z) for f, z in rounded(wing, 0.03, 3)], 1.60, TRIM, axis='x', smooth=True)
    a.prism([(-f, z) for f, z in ((0.462, 0.762), (0.458, 0.745), (0.472, 0.715), (0.49, 0.715), (0.48, 0.765))], 1.56, LEATHER, axis='x')
    # instruments under a small hood before the driver
    hood = [(0.215 * math.cos(t), 0.80 + 0.105 * math.sin(t)) for t in (math.pi * k / 16 for k in range(17))]
    for f0, f1 in ((0.43, 0.66),):
        rows = [[(SEAT + x, -f0, z) for x, z in hood], [(SEAT + x * 0.96, -f1, 0.80 + (z - 0.80) * 0.45) for x, z in hood]]
        for flip in (False, True):
            a.grid(rows, CLOTH, flip=flip)
    a.prism([(SEAT + x * 0.985, z - 0.002) for x, z in hood], 0.01, DARK, axis='y', at=(0, -0.475, 0))
    for x, rr in ((SEAT + 0.105, 0.045), (SEAT, 0.060), (SEAT - 0.105, 0.045)):
        z = 0.832 if rr > 0.05 else 0.820
        a.cyl(rr, 0.008, (x, -0.466, z), GREY, axis='y', seg=24)
        a.cyl(rr - 0.006, 0.010, (x, -0.4655, z), BLACK, axis='y', seg=24)
        a.box((0.005, 0.003, rr * 0.8), (x + rr * 0.25, -0.459, z + rr * 0.25), RED, rot=(0, 45, 0))
    # steering wheel, flat at the bottom
    tilt = Matrix.Translation((SEAT, -0.215, 0.725)) @ Matrix.Rotation(math.radians(68), 4, 'X')
    ring = []
    for k in range(36):
        t = 2 * math.pi * k / 36
        ring.append(tuple(tilt @ Vector((0.176 * math.cos(t), max(-0.140, 0.172 * math.sin(t)), 0))))
    a.tube(ring, 0.0145, CLOTH, seg=8, closed=True)
    for t in (0, 180, 270):
        d = Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), 0))
        a.tube([tuple(tilt @ (d * 0.03 + Vector((0, 0, -0.018)))), tuple(tilt @ (d * (0.172 if t != 270 else 0.138)))], [0.014, 0.010], GREY, seg=6)
    a.tube([tuple(tilt @ Vector((0, 0, z))) for z in (-0.05, 0.004)], [0.052, 0.044], BLACK, seg=18)
    a.tube([tuple(tilt @ Vector((0, 0, -0.04))), (SEAT, -0.56, 0.60)], 0.032, TRIM, seg=10)
    for x in (-0.11, 0.11):  # paddles
        a.tube([tuple(tilt @ Vector((x * 0.4, 0.02, -0.035))), tuple(tilt @ Vector((x, 0.045, -0.035)))], 0.008, GREY, seg=5)
    # middle: tunnel, lever, screen, vents
    a.prism([(-f, z) for f, z in ((-0.84, FLOOR - 0.01), (-0.84, 0.50), (-0.60, 0.47), (0.10, 0.455), (0.34, 0.50), (0.56, 0.66), (0.70, 0.66), (0.70, FLOOR - 0.01))], 0.20, TRIM, axis='x', bevel=0.02, seg=2, smooth=True)
    box(-0.42, 0.0, 0.485, (0.34, 0.17, 0.05), LEATHER, 0, 0.02)
    box(0.02, 0.0, 0.463, (0.34, 0.13, 0.015), GREY, 1, 0.005, 2)
    a.tube([(0, -0.06, 0.46), (0, -0.045, 0.545)], [0.010, 0.007], GREY, seg=8)
    a.lathe([(0.0, -0.022), (0.016, -0.016), (0.022, 0.0), (0.016, 0.016), (0.0, 0.022)], (0, -0.043, 0.56), BLACK, seg=14)
    for k in range(3):
        a.cyl(0.016, 0.018, (-0.045 + 0.045 * k, -0.25, 0.492), GREY, seg=14, rot=(-20, 0, 0))
    box(0.455, 0.0, 0.79, (0.02, 0.27, 0.115), BLACK, 12, 0.008, 2)
    box(0.443, 0.0, 0.790, (0.004, 0.25, 0.098), DISPLAY, 12)
    for r in (-0.72, -0.18, 0.18, 0.72):
        a.cyl(0.036, 0.02, (-r, -0.458, 0.742), GREY, axis='y', seg=20)
        a.cyl(0.030, 0.022, (-r, -0.457, 0.742), BLACK, axis='y', seg=20)
        box(0.444, r, 0.742, (0.004, 0.056, 0.006), GREY)
    for r, wide in ((-SEAT - 0.07, 0.05), (-SEAT + 0.05, 0.07)):  # pedals
        box(0.66, r, 0.33, (0.012, wide, 0.11), GREY, -30, 0.004, 1)
    box(0.135, 0.0, 1.072, (0.03, 0.21, 0.055), BLACK, 0, 0.018)  # mirror
    a.tube([(0, -0.15, 1.08), (0, -0.19, 1.105)], 0.008, BLACK, seg=5)
    for s in (-1, 1):  # sun visors
        box(0.02, s * 0.31, 1.098, (0.12, 0.32, 0.012), CLOTH, -12, 0.005, 2)


def trims(car, a):
    """What only this car has: blades in the mouth, air intakes behind the doors, diffuser, four pipes."""
    for z in (0.275, 0.325):
        car.lay(a, 'front', slab(-0.50, z, 0.50, z + 0.010, 0.004), GREY, 0.021)
    for s, view in ((1, 'left'), (-1, 'right')):
        car.lay(a, view, rounded([(-0.90, 0.44), (-0.67, 0.47), (-0.69, 0.70), (-0.76, 0.69)], 0.03), BLACK, 0.005)
        for k in range(3):
            car.lay(a, view, [(-0.86 + 0.035 * k, 0.50 + 0.055 * k), (-0.66 - 0.010 * k, 0.50 + 0.055 * k), (-0.66 - 0.012 * k, 0.507 + 0.055 * k), (-0.86 + 0.037 * k, 0.507 + 0.055 * k)], GREY, 0.011)
    w = car.w
    for s in (-1, 1):
        for x in (0.30, 0.42):
            a.cyl(0.045, 0.16, (s * x, 2.09, 0.295), GREY, axis='y', seg=20)
            a.cyl(0.037, 0.162, (s * x, 2.091, 0.295), TYRE, axis='y', seg=20)
        a.box((0.022, 0.30, 0.10), (s * 0.16, 1.93, 0.215), BLACK, bevel=0.004)
        a.box((0.022, 0.30, 0.10), (s * 0.56, 1.91, 0.215), BLACK, bevel=0.004)
        # skirt along the doors, a lip under the nose
        car.lay(a, 'left' if s > 0 else 'right', slab(-0.88, 0.15, 0.88, 0.205, 0.02), BLACK, 0.006)
    car.lay(a, 'front', slab(-w * 0.80, 0.165, w * 0.80, 0.20, 0.01), BLACK, 0.013)


def sport():
    L, w = 4.35, 0.94
    y = level(0.845, 0.765, L)
    return model('SM_Car_Sport', 'M_Paint_Red', (L, 1.88, 1.24), 2.62, 0.86, 0.335, 0.585, (1.30, 0.855), (2.10, 1.165), 2.50, (1.20, 1.135), (0.26, 0.90),
                 (0.845, 0.765), 0.125, (0.82, 0.62, 0.66, 0.80, 0.70),
                 [(-1.00, -0.66, 0.77, 0.12)],
                 dict(side=dict(joints=[[(0.74, y(0.74)), (0.80, 0.55), (0.74, 0.23)], [(0.74, 0.23), (-0.50, 0.23)], [(-0.60, y(-0.6)), (-0.56, 0.50), (-0.50, 0.23)]],
                                handles=[(-0.42, 0.70)], mirror=(0.60, 0.815), handle=BLACK, r=0.05, gr=0.045),
                      screens=[(0, 0.86, 0, 0.13, 0.71, 0.555, 'above', 0.06), (0, -1.76, 0, -1.03, 0.50, 0.50, 'above', 0.07)],
                      front=[(rounded([(w * 0.50, 0.545), (w * 0.84, 0.60), (w * 0.90, 0.70), (w * 0.80, 0.685), (w * 0.52, 0.585)], 0.02), BLACK, 0.004, True),
                             (rounded([(w * 0.54, 0.560), (w * 0.82, 0.612), (w * 0.865, 0.672), (w * 0.80, 0.650), (w * 0.55, 0.578)], 0.01), WHITE, 0.009, True),
                             (rounded([(-0.56, 0.235), (0.56, 0.235), (0.48, 0.385), (-0.48, 0.385)], 0.04), BLACK, 0.015, False),
                             (rounded([(w * 0.66, 0.235), (w * 0.88, 0.255), (w * 0.86, 0.42), (w * 0.62, 0.365)], 0.03), BLACK, 0.010, True),
                             (slab(w * 0.70, 0.385, w * 0.84, 0.397, 0.004), AMBER, 0.015, True)],
                      rear=[(slab(-w * 0.86, 0.645, w * 0.86, 0.775, 0.03), BLACK, 0.005, False), (slab(-w * 0.82, 0.722, w * 0.82, 0.740, 0.006), RED, 0.010, False),
                            (rounded([(w * 0.48, 0.668), (w * 0.82, 0.668), (w * 0.82, 0.712), (w * 0.53, 0.712)], 0.008), RED, 0.010, True),
                            (slab(w * 0.34, 0.672, w * 0.45, 0.708, 0.006), AMBER, 0.010, True), (slab(w * 0.24, 0.672, w * 0.32, 0.708, 0.006), WHITE, 0.010, True),
                            (rounded([(-w * 0.80, 0.19), (w * 0.80, 0.19), (w * 0.70, 0.40), (-w * 0.70, 0.40)], 0.04), BLACK, 0.008, False)],
                      plates=[(0.455, 'front'), (0.515, 'rear')], aerial=None, pipe=False, bonnet=[[(-0.60, 0.96), (-0.44, 1.92)], [(0.60, 0.96), (0.44, 1.92)], [(-0.44, 1.92), (0.44, 1.92)]]),
                 maker=Sport, bow=0.30, stern=0.17, nose_lean=0.085, tail_lean=0.045, roof_r=0.12, crown=0.02, flare=0.055, edge=0.07, top_r=0.22, drop=0.085, extra=trims)


def main():
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    clear_glass()
    car = sport()
    parked, body, glass = car.build()
    if 'dry' not in words:
        for a in (parked, body, glass):
            a.export()
    parked.place((3, 0, 0))
    body.place()
    glass.place()
    for f in car.axles:  # the wheels the game puts on the body
        for s in (-1, 1):
            one = Asset('SM_Car_Wheel', 'Vehicles', 3000, collision=False)
            build_vehicles.wheel(one, car.r, (s * (car.w - 0.115), -f, car.r), s)
            one.place()
    if 'dry' not in words:
        nt.save('Car_Sport')
        nt.write_qa('A6_Car_Sport', [parked, body, glass])
    if 'none' in words:
        return
    draft = 'draft' in words
    wanted = [x for x in words if x not in ('draft', 'dry')]
    k, samples = (0.6, 10) if draft else (1.0, 28)
    nt.studio((0, 0, 0.6), (0, -10, 2), 40, sun=(50, 0, 35))
    bpy.context.scene.cycles.transparent_max_bounces = 16
    light = bpy.data.lights.new('Lamp', 'AREA')  # in the cabin, only for the pictures
    light.energy, light.size = 1.5, 0.5
    lamp = bpy.data.objects.new('Lamp', light)
    lamp.location = (0, 0.35, 1.13)
    bpy.context.scene.collection.objects.link(lamp)
    f, r, z = EYE
    for name, target, eye, lens, size in (
            ('Front', (0, 0, 0.55), (-3.7, -4.6, 1.45), 42, (1200, 700)), ('Rear', (0, 0, 0.55), (3.6, 4.7, 1.55), 42, (1200, 700)),
            ('Side', (0, 0, 0.60), (-14, 0, 0.9), 100, (1200, 480)), ('Above', (0, 0, 0.5), (-2.6, -3.0, 4.6), 42, (1200, 800)),
            ('Inside', (0.30, 0.02, 0.60), (-1.75, 0.0, 1.33), 34, (1200, 800)), ('Driver', (-r, -2.4, 0.62), (-r, -f, z), 18, (1200, 800)),
            ('Parked', (3, 0, 0.55), (-0.7, -4.6, 1.45), 42, (1200, 700))):
        if wanted and name not in wanted or not wanted and not draft and name == 'Parked':
            continue
        for o in bpy.context.scene.objects:
            if o.type == 'MESH' and o.name.startswith('SM_Car'):
                o.hide_render = (o.name.split('.')[0] == 'SM_Car_Sport') != (name == 'Parked')
        nt.camera(target, eye, lens)
        bpy.context.scene.camera.data.clip_start = 0.02
        nt.render(nt.ART / 'renders' / ('A6_Sport_' + name + '.jpg'), (round(size[0] * k), round(size[1] * k)), samples)


if __name__ == '__main__':
    main()
