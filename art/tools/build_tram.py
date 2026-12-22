"""The GTT tram, Hitachi series 8000 (A3): five modules and one door leaf of art/ASSETS.md.

    blender --background --python art/tools/build_tram.py      (or plain Python with bpy)

Real data: 28 m, 2.40 m wide, 3.48 m tall, five modules, doors on the right side only (contract). Livery and shape from
a photo of the presentation in piazza Vittorio Veneto (Wikimedia Commons, "Hitachi Rail Nuovo Tram Torino 8000"): blue
cab, roof and window frame, white lower sides, yellow panel between the black glass doors, black windscreen and mask,
slanted front. That tram had anniversary films over some windows and lettering on the sides: left out here.
Invented details: every measure not in the contract (window heights, slope of the front, roof boxes, pantograph), the
rear end, the left side, the dark door recess. No logos.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

BLUE, WHITE, YELLOW = 'M_GTT_Blue', 'M_Paint_White', 'M_GTT_Yellow'
GLASS, RUBBER, GREY, BLACK = 'M_Glass_Dark', 'M_Rubber_Black', 'M_Metal_Grey', 'M_Metal_Black'
LENGTHS = (7.0, 4.4, 5.6, 4.4, 6.2)
# half width of the body at each height (m): slightly tucked skirt, straight side, rounded shoulders, roof
PROFILE = [(0.22, 1.14), (0.45, 1.175), (0.95, 1.195), (1.02, 1.197), (1.8, 1.195), (2.50, 1.165), (2.58, 1.16),
           (2.75, 1.135), (2.92, 1.08), (3.03, 0.99), (3.10, 0.84), (3.13, 0.55), (3.14, 0.0)]
DOOR = 0.65  # half width of a double door
DOORS = (-1.0, 1.0)


def half(z):
    for (z0, w0), (z1, w1) in zip(PROFILE, PROFILE[1:]):
        if z <= z1:
            return w0 + (w1 - w0) * (z - z0) / (z1 - z0)
    return 0.0


def put(s, r, z):
    """(forward, right, up) of the tram -> Blender (front -Y, own right -X)."""
    return (-r, -s, z)


class Module(Asset):
    def __init__(self, index, budget):
        super().__init__('SM_GTT8000_Module%d' % index, 'Tram', budget)
        self.L = LENGTHS[index]
        self.polys = {}

    def poly(self, mat, *pts):
        self.polys.setdefault(mat, []).append([put(*p) for p in pts])

    def flush(self):
        """Joins the panels of each paint and turns every face outwards (away from the tram's axis)."""
        for mat, polys in self.polys.items():
            b = bmesh.new()
            for p in polys:
                try:
                    b.faces.new([b.verts.new(c) for c in p])
                except ValueError:
                    pass
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
            bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-4)
            b.normal_update()
            lim = self.L / 2 - 1.8
            for f in b.faces:
                c = f.calc_center_median()
                axis = Vector((0, max(-lim, min(lim, c.y)), 1.6))
                if f.normal.dot(c - axis) < 0:
                    f.normal_flip()
            b.normal_update()
            self._add(b, mat, None, smooth=True)
        self.polys = {}

    def side(self, right, s0, s1, z0, z1, mat, out=0.0, step=0.7):
        """A panel of the side following the body's profile."""
        zs = [z0] + [z for z, _ in PROFILE if z0 + 1e-6 < z < z1 - 1e-6] + [z1]
        n = max(1, round((s1 - s0) / step))
        k = 1 if right else -1
        for i in range(n):
            a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
            for za, zb in zip(zs, zs[1:]):
                wa, wb = k * (half(za) + out), k * (half(zb) + out)
                self.poly(mat, (a, wa, za), (b, wa, za), (b, wb, zb), (a, wb, zb))

    def slab(self, s0, s1, r0, r1, z0, z1, mat, bevel=0.0, rot=None):
        c = put((s0 + s1) / 2, (r0 + r1) / 2, (z0 + z1) / 2)
        return self.box((abs(r1 - r0), abs(s1 - s0), abs(z1 - z0)), c, mat, bevel=bevel, rot=rot, seg=2 if bevel > 0.02 else 1)

    def straight(self, s0, s1, lower=WHITE, right=True, left=True):
        """A stretch of body: painted lower side, band of windows, blue frame above, roof."""
        for k, wanted in ((True, right), (False, left)):
            if wanted:
                self.side(k, s0, s1, 0.22, 1.02, lower)
                self.windows(k, s0, s1)
            self.side(k, s0, s1, 2.50, 3.14, BLUE)

    def windows(self, right, s0, s1):
        self.side(right, s0, s1, 1.02, 2.50, GLASS, out=0.0)
        n = max(1, round((s1 - s0) / 1.5))
        for i in range(1, n):  # thin joints between the panes
            s = s0 + (s1 - s0) * i / n
            self.side(right, s - 0.012, s + 0.012, 1.02, 2.50, RUBBER, out=0.004)
        self.side(right, s0, s1, 2.14, 2.155, RUBBER, out=0.004)  # opening top light
        self.side(right, s0, s1, 1.005, 1.03, RUBBER, out=0.003)

    def end(self, s, sign):
        """Flat dark end wall and half of the bellows."""
        ring = [(half(z), z) for z, _ in PROFILE]
        pts = [(s, w, z) for w, z in ring] + [(s, -w, z) for w, z in reversed(ring[:-1])]
        c = (s, 0, 1.6)
        for a, b in zip(pts, pts[1:] + pts[:1]):
            self.poly(RUBBER, c, a, b)
        for i in range(2):
            a = s + sign * 0.026 * i
            self.poly_ring(a, a + sign * 0.013, 0.07, 0.035)
            self.poly_ring(a + sign * 0.013, a + sign * 0.026, 0.035, 0.07)

    def poly_ring(self, a, b, ia, ib):
        ring = [(half(z), z) for z, _ in PROFILE]
        loop = ring + [(-w, z) for w, z in reversed(ring[:-1])]
        for (w0, z0), (w1, z1) in zip(loop, loop[1:] + loop[:1]):
            f = lambda w, z, i: (w * (1 - i / 1.2), 1.7 + (z - 1.7) * (1 - i / 1.5))  # noqa: E731
            (p0, q0), (p1, q1), (p2, q2), (p3, q3) = f(w0, z0, ia), f(w1, z1, ia), f(w1, z1, ib), f(w0, z0, ib)
            self.poly(RUBBER, (a, p0, q0), (a, p1, q1), (b, p2, q2), (b, p3, q3))

    def roof(self, s0, s1, vents=2):
        """Equipment on the roof behind blue fairings (3.12-3.48 m)."""
        for k in (-1, 1):
            self.prism([(k * 1.02, 3.02), (k * 0.86, 3.40), (k * 0.80, 3.43), (k * 0.78, 3.05)], s1 - s0, BLUE, axis='y',
                       at=put((s0 + s1) / 2, 0, 0), bevel=0.012)
            for i in range(vents):
                c = s0 + (s1 - s0) * (i + 0.5) / vents
                for j in range(5):  # slanted grilles
                    self.box((0.02, 0.05, 0.26), put(c - 0.24 + 0.12 * j, k * 0.945, 3.225), BLACK, rot=(0, k * 23, 0))
        self.slab(s0 + 0.05, s1 - 0.05, -0.76, 0.76, 3.10, 3.40, GREY, bevel=0.03)
        n = max(1, round((s1 - s0) / 1.3))
        for i in range(n):
            c = s0 + (s1 - s0) * (i + 0.5) / n
            self.slab(c - 0.45, c + 0.45, -0.55, 0.55, 3.38, 3.46, GREY, bevel=0.02)
            self.cyl(0.27, 0.02, put(c, 0, 3.465), BLACK, seg=20)

    def bogie(self, s):
        for a in (-0.9, 0.9):
            for r in (-0.80, 0.80):
                self.cyl(0.29, 0.12, put(s + a, r, 0.29), BLACK, axis='x', seg=24)
                self.cyl(0.17, 0.02, put(s + a, r * 1.09, 0.29), GREY, axis='x', seg=16)
        self.slab(s - 1.3, s + 1.3, -0.72, 0.72, 0.16, 0.42, BLACK, bevel=0.03)

    def floor(self, back=0.05, front=0.05):
        self.slab(-self.L / 2 + back, self.L / 2 - front, -1.08, 1.08, 0.20, 0.26, BLACK)

    def nose(self, s0, tip, zs, cols, paint, n=2.7, sign=1):
        """The rounded end: for every height, a superellipse from one side to the other through tip(z)."""
        def p(t, z):
            c, q = math.cos(t), math.sin(t)
            r = half(z) * math.copysign(abs(c) ** (2 / n), c)
            return (sign * (s0 + (tip(z) - s0) * abs(q) ** (2 / n)), r, z)
        for i, (za, zb) in enumerate(zip(zs, zs[1:])):
            for j, (ta, tb) in enumerate(zip(cols, cols[1:])):
                self.poly(paint(i, j, (za + zb) / 2, (ta + tb) / 2), p(ta, za), p(tb, za), p(tb, zb), p(ta, zb))
        return p


def spread(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def cab():
    m = Module(0, 60000)
    back, front = -m.L / 2, m.L / 2
    s0 = 1.0  # the nose starts here
    m.straight(back, s0 - 0.9)
    m.side(True, s0 - 0.9, s0, 0.22, 3.14, BLUE)  # the blue wraps the cab
    m.side(False, s0 - 0.9, s0, 0.22, 3.14, BLUE)
    for r in (True, False):  # cab door glass, cut on a slant like the blue band
        k = 1 if r else -1
        for za, zb in zip(spread(1.02, 2.5, 6), spread(1.02, 2.5, 6)[1:]):
            wa, wb = k * (half(za) + 0.005), k * (half(zb) + 0.005)
            m.poly(GLASS, (s0 - 0.75, wa, za), (s0, wa, za), (s0, wb, zb), (s0 - 0.75, wb, zb))

    def tip(z):
        if z < 0.95:
            return front - 0.10 + 0.10 * math.sin(math.pi * min(1, max(0, (z - 0.22) / 0.95)))
        # slanted windscreen, softer at the top
        t = (z - 0.95) / (3.14 - 0.95)
        return front - 0.03 - 1.05 * t ** 1.15 - 0.75 * max(0, t - 0.82) / 0.18
    zs = [0.22, 0.34, 0.45] + spread(0.56, 1.02, 4) + spread(1.02, 2.72, 14)[1:] + [2.82, 2.92, 3.0, 3.06, 3.10, 3.125, 3.14]
    side = spread(0.0, 0.62, 8)
    cols = side + spread(0.62, math.pi - 0.62, 26)[1:] + [math.pi - c for c in reversed(side)][1:]

    def paint(_i, _j, z, t):
        a = min(t, math.pi - t)
        if 1.02 < z < 2.95 and a > 0.62:
            return GLASS
        if 0.56 < z < 1.02 and a > 0.62:
            return BLACK  # the mask with the lights
        if 1.02 < z < 2.36 and a < 0.31:
            return GLASS  # side window of the cab
        return BLUE
    p = m.nose(s0, tip, zs, cols, paint)

    def at(t, z, out=0.0):
        a, b, c = p(t, z), p(t + 0.01, z), p(t, z + 0.01)
        nrm = (Vector(b) - Vector(a)).cross(Vector(c) - Vector(a)).normalized()
        if nrm.x < 0:
            nrm = -nrm
        return tuple(Vector(a) + nrm * out)
    for side_ in (1, -1):
        def q(t, z, out=0.012, side_=side_):
            return at(t if side_ > 0 else math.pi - t, z, out)
        for k in range(3):  # LED lights: three pieces that follow the curve
            for j in range(3):
                t0 = 0.67 + 0.105 * k + 0.03 * j
                m.poly('M_Light_White', q(t0, 0.83 - 0.012 * k), q(t0 + 0.028, 0.83 - 0.012 * k),
                       q(t0 + 0.028, 0.93 - 0.012 * k), q(t0, 0.93 - 0.012 * k))
        for j in range(6):
            t0 = 0.70 + 0.05 * j
            m.poly('M_Light_Red' if j < 2 else 'M_Light_White', q(t0, 0.66), q(t0 + 0.05, 0.66), q(t0 + 0.05, 0.685), q(t0, 0.685))
        arm = [q(0.80 + 0.26 * k, 1.08 + 0.16 * k, 0.03) for k in range(4)]  # wiper
        m.tube([put(*v) for v in arm], 0.011, RUBBER, seg=5)
        m.tube([put(*q(1.02 + 0.03 * k, 1.2 + 0.2 * k, 0.022)) for k in range(5)], 0.009, RUBBER, seg=4)
        # mirror camera on a short arm
        a = q(0.30, 2.42, 0.0)
        m.tube([put(*a), put(a[0] + 0.10, a[1] + side_ * 0.10, 2.46)], 0.018, BLACK, seg=6)
        m.slab(a[0] + 0.02, a[0] + 0.24, a[1] + side_ * 0.07, a[1] + side_ * 0.15, 2.22, 2.52, BLACK, bevel=0.025)
    # destination display at the top of the windscreen, with its own slot
    ts = spread(math.pi / 2 - 0.62, math.pi / 2 + 0.62, 10)
    for k, (ta, tb) in enumerate(zip(ts, ts[1:])):
        for za, zb in ((2.44, 2.58), (2.58, 2.72)):
            q = [at(ta, za, 0.012), at(tb, za, 0.012), at(tb, zb, 0.012), at(ta, zb, 0.012)]
            m.quad([put(*v) for v in q], 'M_Display', uvs=[(k * 0.12, za - 2.44), (k * 0.12 + 0.12, za - 2.44),
                                                          (k * 0.12 + 0.12, zb - 2.44), (k * 0.12, zb - 2.44)])
    print('display centre (forward, right, up):', [round(v, 3) for v in at(math.pi / 2, 2.58, 0.02)])
    m.slab(front - 0.6, front - 0.16, -0.62, 0.62, 0.12, 0.30, BLACK, bevel=0.03)
    m.end(back, -1)
    m.roof(back + 0.25, s0 + 0.2, vents=3)
    m.bogie(-1.0)
    m.slab(-1.3, -0.7, 1.185, 1.20, 0.45, 0.72, YELLOW)
    m.slab(-1.3, -0.7, -1.20, -1.185, 0.45, 0.72, YELLOW)
    m.floor(front=2.0)
    m.flush()
    return m.collide((2.4, m.L, 3.2), (0, 0, 1.75))


def doors(index):
    m = Module(index, 30000)
    a, b = -m.L / 2, m.L / 2
    m.straight(a, b, right=False, lower=YELLOW)
    # right side: panels around the two double doors
    edges = [a, DOORS[0] - DOOR, DOORS[0] + DOOR, DOORS[1] - DOOR, DOORS[1] + DOOR, b]
    for k in (0, 2, 4):
        s0, s1 = edges[k], edges[k + 1]
        m.side(True, s0, s1, 0.22, 1.02, YELLOW)
        m.windows(True, s0, s1)
    top = 2.20
    for c in DOORS:
        s0, s1 = c - DOOR, c + DOOR
        m.side(True, s0, s1, top, 2.50, BLACK)
        # recess seen when the doors are open
        for s in (s0, s1):
            m.slab(s - 0.01, s + 0.01, 0.70, 1.165, 0.22, top, RUBBER)
        m.slab(s0, s1, 0.68, 0.70, 0.30, top, GREY)
        m.slab(s0, s1, 0.70, 1.15, 0.20, 0.31, GREY)
        m.slab(s0, s1, 1.10, 1.15, 0.305, 0.316, YELLOW)
        m.slab(s0, s1, 0.70, 1.15, top - 0.02, top, 'M_Light_White')
        m.tube([put(c, 0.80, 0.31), put(c, 0.80, top)], 0.018, YELLOW, seg=8)
        m.side(True, s0 - 0.02, s1 + 0.02, top, top + 0.03, RUBBER, out=0.01)
        m.slab(c - 0.12, c + 0.12, 1.175, 1.195, 2.32, 2.36, 'M_Light_Red')
    m.end(a, -1)
    m.end(b, 1)
    m.roof(a + 0.25, b - 0.25)
    m.floor()
    m.flush()
    return m.collide((2.4, m.L, 3.2), (0, 0, 1.75))


def middle():
    m = Module(2, 40000)
    a, b = -m.L / 2, m.L / 2
    m.straight(a, b)
    m.end(a, -1)
    m.end(b, 1)
    m.roof(a + 0.25, -0.55, vents=1)
    m.roof(1.75, b - 0.25, vents=1)
    m.bogie(0)
    m.floor()
    for k in (-1, 1):
        m.slab(-0.3, 0.3, k * 1.185, k * 1.20, 0.45, 0.72, YELLOW)
    # pantograph: base, lower and upper arm, two contact strips with horns (raised to 5.0 m)
    m.slab(-0.45, 1.65, -0.55, 0.55, 3.12, 3.2, GREY, bevel=0.02)
    for s in (-0.30, 1.45):
        for r in (-0.45, 0.45):
            m.lathe([(0.05, 3.2), (0.075, 3.23), (0.05, 3.26), (0.075, 3.29), (0.04, 3.34)], put(s, r, 0), 'M_Paint_Red', seg=12)
    for r in (-0.45, 0.45):
        m.tube([put(-0.35, r, 3.36), put(1.5, r, 3.36)], 0.025, BLACK, seg=8)
    for s in (-0.30, 1.45):
        m.tube([put(s, -0.45, 3.36), put(s, 0.45, 3.36)], 0.025, BLACK, seg=8)
    knee = (1.55, 4.15)
    m.tube([put(0.0, 0, 3.40), put(knee[0], 0, knee[1])], [0.05, 0.035], BLACK, seg=10)
    m.tube([put(0.35, 0.12, 3.40), put(knee[0] + 0.08, 0.05, knee[1] - 0.04)], 0.014, GREY, seg=6)
    for r in (-1, 1):
        m.tube([put(knee[0], 0.05 * r, knee[1]), put(0.30, 0.42 * r, 4.93)], 0.018, BLACK, seg=8)
    m.tube([put(0.30, -0.45, 4.93), put(0.30, 0.45, 4.93)], 0.018, BLACK, seg=8)
    for s in (0.12, 0.48):
        m.tube([put(s, -0.86, 4.80), put(s, -0.72, 4.95), put(s, -0.55, 5.0), put(s, 0.55, 5.0), put(s, 0.72, 4.95),
                put(s, 0.86, 4.80)], 0.017, GREY, seg=8)
    for r in (-0.4, 0.4):
        m.tube([put(0.12, r, 4.98), put(0.48, r, 4.98)], 0.012, BLACK, seg=6)
    m.flush()
    return m.collide((2.4, m.L, 3.2), (0, 0, 1.75))


def rear():
    m = Module(4, 50000)
    back, front = -m.L / 2, m.L / 2
    s0 = back + 1.0
    m.straight(s0, front)
    m.end(front, 1)

    def tip(z):
        t = max(0.0, (z - 1.0) / 2.14)
        return m.L / 2 - 0.05 + 0.05 * math.sin(math.pi * min(1, z / 1.2)) - 0.22 * t ** 1.5 - 0.6 * max(0, t - 0.86) / 0.14
    zs = [0.22, 0.34, 0.45, 0.56, 0.78, 1.02] + spread(1.02, 2.5, 8)[1:] + [2.62, 2.75, 2.84, 2.92, 3.0, 3.06, 3.10, 3.125, 3.14]
    side = spread(0.0, 0.62, 6)
    cols = side + spread(0.62, math.pi - 0.62, 16)[1:] + [math.pi - c for c in reversed(side)][1:]

    def paint(_i, _j, z, t):
        a = min(t, math.pi - t)
        if 1.02 < z < 2.5:
            return GLASS if a > 0.62 or a < 0.42 else BLUE
        if 0.56 < z < 1.02 and a > 0.62:
            return BLACK
        return BLUE
    p = m.nose(-s0, tip, zs, cols, paint, n=3.4, sign=-1)
    for k in (1, -1):
        for j in range(4):
            t0 = 0.70 + 0.05 * j
            ts = (t0, t0 + 0.05) if k > 0 else (math.pi - t0, math.pi - t0 - 0.05)
            pts = [p(ts[0], 0.82), p(ts[1], 0.82), p(ts[1], 0.94), p(ts[0], 0.94)]
            m.poly('M_Light_Red', *[(s - 0.012, r * 1.004, z) for s, r, z in pts])
    lo, hi = p(math.pi / 2, 2.56), p(math.pi / 2, 2.78)
    m.quad([put(lo[0] - 0.02, -0.4, lo[2]), put(lo[0] - 0.02, 0.4, lo[2]), put(hi[0] - 0.02, 0.4, hi[2]), put(hi[0] - 0.02, -0.4, hi[2])],
           'M_Display', uvs=[(0, 0), (0.8, 0), (0.8, 0.22), (0, 0.22)])
    m.slab(back + 0.16, back + 0.6, -0.62, 0.62, 0.12, 0.30, BLACK, bevel=0.03)
    m.roof(s0 + 0.3, front - 0.25, vents=3)
    m.bogie(0.4)
    for k in (-1, 1):
        m.slab(0.1, 0.7, k * 1.185, k * 1.20, 0.45, 0.72, YELLOW)
    m.floor(back=0.9)
    m.flush()
    return m.collide((2.4, m.L, 3.2), (0, 0, 1.75))


def door_leaf():
    """0.65 x 2.1 m; hinge edge at the origin, the leaf goes towards Blender +X (Unreal -Y); outside is -Y."""
    a = Asset('SM_GTT8000_DoorLeaf', 'Tram', 3000, collision=False)
    w, h = 0.65, 2.1
    a.box((w - 0.004, 0.03, h), (w / 2, 0, h / 2), BLACK, bevel=0.006)
    a.box((w - 0.09, 0.008, h - 0.13), (w / 2, -0.016, h / 2 + 0.01), GLASS, bevel=0.003)
    a.box((0.018, 0.04, h), (w - 0.009, 0, h / 2), RUBBER, bevel=0.004)
    a.box((w - 0.09, 0.004, 0.035), (w / 2, -0.021, 0.20), YELLOW)
    a.box((0.024, 0.03, 1.0), (0.12, 0.03, 1.15), YELLOW, bevel=0.006)  # inside handrail
    return a


def main():
    nt.reset()
    mods = [cab(), doors(1), middle(), doors(3), rear()]
    for m in mods:
        m.export()
    leaf = door_leaf().export()
    s = 14.0
    for i, m in enumerate(mods):
        c = s - m.L / 2
        m.place(put(c, 0, 0))
        if i in (1, 3):
            for d in DOORS:
                for e in (-1, 1):
                    place_leaf(leaf, put(c + d - e * DOOR, 1.23, 0.05), e)
        s -= m.L + 0.1
    ground = Asset('Sample_Street', 'none', 10 ** 6, collision=False)
    ground.box((7, 60, 0.05), (0, 0, -0.03), 'M_Luserna_Stone')
    for r in (-0.7225, 0.7225):
        ground.box((0.07, 60, 0.03), (r, 0, -0.012), GREY)
    ground.place()
    nt.studio(put(6, 0, 1.6), put(21.5, 9.0, 1.7), 40)
    nt.render(nt.ART / 'renders' / 'A3_Tram_Front.jpg', (1400, 800), 20)
    nt.camera(put(0, 0, 1.9), put(0, 27, 3.2), 38)
    nt.render(nt.ART / 'renders' / 'A3_Tram_Side.jpg', (1500, 480), 16)
    nt.camera(put(-9, 0, 1.6), put(-21, 7.5, 2.4), 40)
    nt.render(nt.ART / 'renders' / 'A3_Tram_Rear.jpg', (1000, 650), 16)
    nt.save('GTT8000')
    nt.write_qa('A3', mods + [leaf])


def place_leaf(leaf, at, extent):
    """As Transit/GttTram does: outside to the tram's right; the leaf that opens the other way is mirrored."""
    for ob in leaf._objects(False):
        m = Matrix.Translation(at) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
        ob.matrix_world = m @ Matrix.Scale(-1, 4, (1, 0, 0)) if extent < 0 else m
        bpy.context.scene.collection.objects.link(ob)


if __name__ == '__main__':
    main()
