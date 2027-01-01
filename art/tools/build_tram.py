"""The GTT tram, Hitachi series 8000 (A3): five modules with their inside and panes, and one door leaf (art/ASSETS.md).

    blender --background --python art/tools/build_tram.py      (`-- none`: only the files; `-- dry`: no files; `-- draft`: small pictures;
                                                                `-- Inside Lounge`: only those pictures)

    SM_GTT8000_Module0..4        the shell with window holes, two open doorways in 1 and 3, and the inside (build_tram_inside.py)
    SM_GTT8000_Module0..4_Glass  the see-through panes of each, same pivot: apart because Nanite draws no see-through material
    SM_GTT8000_DoorLeaf          one leaf with its pane

Real data: 28 m, 2.40 m wide, 3.48 m tall, five modules, doors on the right side only (contract). Livery and shape from
photos of trams 8035, 8020, 8015 and 8017 in service (Wikimedia Commons, category "GTT 8000"): blue cab and roof, lemon
yellow lower side that ends in a curve on the blue cab, black band of windows up to the shoulder, grey ribbed bellows,
large rounded windscreen with the display behind its top, black beak with round LED lights, smooth roof.
Invented details: every measure not in the contract (window heights, slope of the front, roof units, pantograph), the
rear end, the draught screens, the panes being clear (the real ones have a film). The GTT logo and the car numbers are left out.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import build_tram_inside as inside  # noqa: E402
import nt_art as nt  # noqa: E402
from build_bus import CLEAR, clear_glass  # noqa: E402
from nt_art import Asset  # noqa: E402

BLUE, WHITE, YELLOW = 'M_GTT_Blue', 'M_Paint_White', 'M_GTT_Yellow'
WAIST, TOP = 1.02, 2.80  # the band of windows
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


# the slots each module had before it got its inside: the code may count on their order
SLOTS = {0: (GREY, RUBBER, BLACK, 'M_Display', BLUE, YELLOW, GLASS, 'M_Light_White'),
         1: (RUBBER, GREY, YELLOW, 'M_Light_White', 'M_Light_Red', BLUE, BLACK, GLASS),
         2: (BLUE, BLACK, GREY, 'M_Paint_Red', YELLOW, GLASS, RUBBER),
         4: (GREY, 'M_Display', BLACK, BLUE, YELLOW, GLASS, RUBBER, 'M_Light_Red')}
SLOTS[3] = SLOTS[1]


class Module(Asset):
    half = staticmethod(half)

    def __init__(self, index, budget, pane=False):
        super().__init__('SM_GTT8000_Module%d%s' % (index, '_Glass' if pane else ''), 'Tram', budget, collision=not pane)
        self.L = LENGTHS[index]
        self.polys = {}
        if not pane:
            self.glass = Module(index, 3000, True)
            for mat in SLOTS[index]:
                self.slot(mat)

    def poly(self, mat, *pts, inward=False):
        """inward: a face of the lining, that looks at who is inside."""
        into = self.glass if mat == CLEAR and hasattr(self, 'glass') else self
        into.polys.setdefault((mat, inward), []).append([put(*p) for p in pts])

    def flush(self):
        """Joins the panels of each paint and turns every face outwards (away from the tram's axis)."""
        if hasattr(self, 'glass'):
            self.glass.flush()
        for (mat, inward), polys in self.polys.items():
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
                if (f.normal.dot(c - axis) < 0) != inward:
                    f.normal_flip()
            b.normal_update()
            self._add(b, mat, None, smooth=True)
        self.polys = {}

    def side(self, right, s0, s1, z0, z1, mat, out=0.0, step=0.7, inward=False):
        """A panel of the side following the body's profile."""
        zs = [z0] + [z for z, _ in PROFILE if z0 + 1e-6 < z < z1 - 1e-6] + [z1]
        n = max(1, round((s1 - s0) / step))
        k = 1 if right else -1
        for i in range(n):
            a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
            for za, zb in zip(zs, zs[1:]):
                wa, wb = k * (half(za) + out), k * (half(zb) + out)
                self.poly(mat, (a, wa, za), (b, wa, za), (b, wb, zb), (a, wb, zb), inward=inward)

    def slab(self, s0, s1, r0, r1, z0, z1, mat, bevel=0.0, rot=None):
        c = put((s0 + s1) / 2, (r0 + r1) / 2, (z0 + z1) / 2)
        return self.box((abs(r1 - r0), abs(s1 - s0), abs(z1 - z0)), c, mat, bevel=bevel, rot=rot, seg=2 if bevel > 0.02 else 1)

    def straight(self, s0, s1, lower=YELLOW, right=True, left=True):
        """A stretch of body: painted lower side, band of windows, blue frame above, roof."""
        for k, wanted in ((True, right), (False, left)):
            if wanted:
                self.side(k, s0, s1, 0.22, 1.02, lower)
                self.windows(k, s0, s1)
            self.side(k, s0, s1, TOP, 3.14, BLUE)

    def windows(self, right, s0, s1):
        self.side(right, s0, s1, WAIST, 2.47, CLEAR)
        for inward in (False, True):
            self.side(right, s0, s1, 2.47, 2.53, GLASS, inward=inward)
        self.side(right, s0, s1, 2.53, TOP, CLEAR)
        n = max(1, round((s1 - s0) / 1.5))
        for i in range(1, n):  # thin joints between the panes
            s = s0 + (s1 - s0) * i / n
            self.side(right, s - 0.012, s + 0.012, WAIST, 2.50, RUBBER, out=0.004)
        self.side(right, s0, s1, 2.49, 2.51, RUBBER, out=0.004)  # joint with the curved upper glass
        for i in range(n):  # opening top lights
            s = s0 + (s1 - s0) * i / n
            self.side(right, s + 0.12, s + (s1 - s0) / n - 0.12, 2.10, 2.12, RUBBER, out=0.004)
        self.side(right, s0, s1, 1.005, 1.03, RUBBER, out=0.003)
        inside.windows(self, 1 if right else -1, s0, s1, [s0 + (s1 - s0) * i / n for i in range(1, n)])

    def end(self, s, sign, narrow=False):
        """Dark end wall with the way through, and half of the bellows. narrow: the module whose bellows go into the other."""
        inside.end(self, s, sign, narrow)
        for i in range(2):  # two grey ribs on each side of the joint
            a = s + sign * 0.026 * i
            self.poly_ring(a, a + sign * 0.013, 0.05, 0.0)
            self.poly_ring(a + sign * 0.013, a + sign * 0.026, 0.0, 0.05)

    def poly_ring(self, a, b, ia, ib):
        ring = [(half(z), z) for z, _ in PROFILE]
        loop = ring + [(-w, z) for w, z in reversed(ring[:-1])]
        for (w0, z0), (w1, z1) in zip(loop, loop[1:] + loop[:1]):
            f = lambda w, z, i: (w * (1 - i / 1.2), 1.7 + (z - 1.7) * (1 - i / 1.5))  # noqa: E731
            (p0, q0), (p1, q1), (p2, q2), (p3, q3) = f(w0, z0, ia), f(w1, z1, ia), f(w1, z1, ib), f(w0, z0, ib)
            for inward in (False, True):
                self.poly(GREY, (a, p0, q0), (a, p1, q1), (b, p2, q2), (b, p3, q3), inward=inward)

    def roof(self, s0, s1, vents=2):
        """Low units along the middle of the smooth roof, grilles on the shoulders."""
        self.slab(s0, s1, -0.62, 0.62, 3.08, 3.24, BLUE, bevel=0.05)
        for i in range(vents):
            c = s0 + (s1 - s0) * (i + 0.5) / vents
            self.slab(c - 0.55, c + 0.55, -0.48, 0.48, 3.20, 3.32, BLUE, bevel=0.03)
            for d in (-0.27, 0.27):
                self.cyl(0.2, 0.02, put(c + d, 0, 3.325), BLACK, seg=20)
        c = (s0 + s1) / 2
        for k in (True, False):
            for j in range(9):
                if j != 4:
                    self.side(k, c - 0.50 + 0.11 * j, c - 0.42 + 0.11 * j, 2.95, 3.06, BLACK, out=0.006)

    def bogie_panel(self, s):
        """The raised yellow panel with a grille in front of a bogie."""
        for k in (-1, 1):
            q = [(s - 0.95, 0.24), (s + 0.95, 0.24), (s + 0.80, 0.74), (s - 0.80, 0.74)]
            for out, mat in ((0.022, YELLOW),):
                f = [(a, k * (half(z) + out), z) for a, z in q]
                b = [(a, k * (half(z) - 0.01), z) for a, z in q]
                self.poly(mat, *f)
                for i in range(4):
                    self.poly(mat, f[i], f[(i + 1) % 4], b[(i + 1) % 4], b[i])
            for i in range(7):
                for j in range(4):
                    a, z = s - 0.24 + 0.075 * i, 0.40 + 0.06 * j
                    self.poly(BLACK, *[(x, k * (half(y) + 0.026), y) for x, y in
                                       ((a, z), (a + 0.05, z), (a + 0.05, z + 0.03), (a, z + 0.03))])

    def bogie(self, s):
        for a in (-0.9, 0.9):
            for r in (-0.80, 0.80):
                self.cyl(0.29, 0.12, put(s + a, r, 0.29), BLACK, axis='x', seg=24)
                self.cyl(0.17, 0.02, put(s + a, r * 1.09, 0.29), GREY, axis='x', seg=16)
        self.slab(s - 1.3, s + 1.3, -0.72, 0.72, 0.16, 0.33, BLACK, bevel=0.03)
        self.bogie_panel(s)

    def floor(self, back=0.05, front=0.05):
        self.slab(-self.L / 2 + back, self.L / 2 - front, -1.08, 1.08, 0.20, 0.26, BLACK)

    def nose(self, s0, tip, zs, cols, paint, n=2.7, sign=1, lining=(0.35, 2.55)):
        """The rounded end: for every height, a superellipse from one side to the other through tip(z); inside, its lining between
        two heights. paint: the material of a cell, None for a pane. Returns the surface: p(t, z, inset), or p(None, z, inset, r)."""
        def p(t, z, inset=0.0, r=None):
            w, far = half(z) - inset, tip(z) - s0 - inset
            if t is None:
                return (sign * (s0 + far * max(0.0, 1 - (abs(r) / w) ** n) ** (1 / n)), r, z)
            c, q = math.cos(t), math.sin(t)
            return (sign * (s0 + far * abs(q) ** (2 / n)), w * math.copysign(abs(c) ** (2 / n), c), z)
        self.round = (s0, tip, n, sign)
        rows, last = len(zs) - 1, len(cols(zs[0])) - 2

        def cell(i, j):
            return paint(j, (zs[i] + zs[i + 1]) / 2)
        for i, (za, zb) in enumerate(zip(zs, zs[1:])):
            ca, cb = cols(za), cols(zb)  # the columns follow the edges of the glass, so its borders are clean
            for j in range(last + 1):
                mat = cell(i, j)
                corners = (ca[j], za), (ca[j + 1], za), (cb[j + 1], zb), (cb[j], zb)
                self.poly(mat or CLEAR, *[p(*q) for q in corners])
                if mat is None or zb <= lining[0] or za >= lining[1]:
                    continue
                self.poly(inside.TRIM, *[p(*q, 0.045) for q in corners], inward=True)
                for ii, jj, e0, e1 in ((i, j - 1, 0, 3), (i, j + 1, 1, 2), (i - 1, j, 0, 1), (i + 1, j, 3, 2)):  # the thickness round a pane
                    if 0 <= ii < rows and 0 <= jj <= last and cell(ii, jj) is None:
                        a, b = corners[e0], corners[e1]
                        self.quad([put(*q) for q in (p(*a), p(*b), p(*b, 0.045), p(*a, 0.045))], RUBBER, both=True)
        return p


def spread(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


NS, NB, NG = 6, 4, 34  # columns of the nose on each side: side window, blue pillar, windscreen


def columns(inner, edge):
    """Columns of the nose at one height: angle where the side window ends, angle where the windscreen starts."""
    half_ = spread(0.0, inner, NS) + spread(inner, edge, NB)[1:]
    return half_ + spread(edge, math.pi - edge, NG)[1:] + [math.pi - a for a in reversed(half_)][1:]


def zone(j):
    last = 2 * (NS + NB) + NG - 1
    k = min(j, last - j)
    return 'side' if k < NS else 'pillar' if k < NS + NB else 'front'


def cab():
    m = Module(0, 60000)
    back, front = -m.L / 2, m.L / 2
    s0 = 1.0  # the nose starts here
    m.straight(back, s0 - 0.9)
    for k in (True, False):
        m.side(k, s0 - 0.9, s0, TOP, 3.14, BLUE)
        # the yellow ends in a curve, longer at the bottom, on the blue of the cab
        g = 1 if k else -1
        rows = spread(0.22, WAIST, 10)
        for za, zb in zip(rows, rows[1:]):
            ea, eb = [s0 - 0.9 + 0.88 * (1 - ((z - 0.22) / 0.8) ** 1.7) for z in (za, zb)]
            wa, wb = g * half(za), g * half(zb)
            m.poly(YELLOW, (s0 - 0.9, wa, za), (ea, wa, za), (eb, wb, zb), (s0 - 0.9, wb, zb))
            m.poly(BLUE, (ea, wa, za), (s0, wa, za), (s0, wb, zb), (eb, wb, zb))
    for r in (True, False):  # cab door glass, cut on a slant like the blue band
        k = 1 if r else -1
        rows = spread(WAIST, 2.5, 6)
        for za, zb in zip(rows, rows[1:]):
            m.poly(CLEAR, (s0 - 0.9, k * half(za), za), (s0, k * half(za), za), (s0, k * half(zb), zb), (s0 - 0.9, k * half(zb), zb))
        rows = spread(2.5, TOP, 5)
        for za, zb in zip(rows, rows[1:]):  # the upper glass ends on a slant
            ea, eb = [s0 - 0.9 * ((z - 2.5) / (TOP - 2.5)) ** 0.6 for z in (za, zb)]
            for w, blue, inward in ((0.0, BLUE, False), (0.04, inside.TRIM, True)):
                wa, wb = k * (half(za) - w), k * (half(zb) - w)
                if not w:
                    m.poly(CLEAR, (s0 - 0.9, wa, za), (ea, wa, za), (eb, wb, zb), (s0 - 0.9, wb, zb))
                m.poly(blue, (ea, wa, za), (s0, wa, za), (s0, wb, zb), (eb, wb, zb), inward=inward)
            m.quad([put(ea, k * half(za), za), put(eb, k * half(zb), zb), put(eb, k * (half(zb) - 0.04), zb), put(ea, k * (half(za) - 0.04), za)], RUBBER, both=True)
        inside.windows(m, k, s0 - 0.9, s0, [])

    def tip(z):
        if z < 0.95:
            return front - 0.10 + 0.10 * math.sin(math.pi * min(1, max(0, (z - 0.22) / 0.95)))
        # slanted windscreen, softer at the top
        t = (z - 0.95) / (3.14 - 0.95)
        return front - 0.03 - 1.05 * t ** 1.15 - 0.75 * max(0, t - 0.82) / 0.18
    zs = [0.22, 0.30, 0.38, 0.46, 0.54] + spread(0.62, 1.02, 4) + spread(1.02, 2.44, 12)[1:] + [2.50, 2.61, 2.72, 2.82, 2.92, 3.0, 3.06, 3.10, 3.125, 3.14]

    def cols(z):
        # one black shape: beak, lights, windscreen, with rounded top corners and a narrower foot
        edge = 0.62 + 0.55 * max(0, (0.62 - z) / 0.24) ** 1.5 * 0.6 + 1.5 * max(0, z - 2.72) ** 1.5
        return columns(0.44 - 0.13 * max(0, min(z, 2.5) - WAIST), edge)

    def paint(j, z):
        where = zone(j)
        if where == 'front' and 0.38 < z < 3.0:
            return None if WAIST < z < 2.44 else GLASS if z > WAIST else BLACK  # behind the display it stays dark
        return None if where == 'side' and WAIST < z < 2.50 else BLUE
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
        for t0, z0, rad in ((0.70, 0.90, 0.055), (0.80, 0.86, 0.045), (0.885, 0.83, 0.038)):  # round LED lights
            c = Vector(q(t0, z0, 0.012))
            e1 = (Vector(q(t0 + 0.02, z0, 0.012)) - c).normalized()
            e2 = (Vector(q(t0, z0 + 0.02, 0.012)) - c).normalized()
            ring = [tuple(c + e1 * rad * math.cos(x) + e2 * rad * math.sin(x)) for x in spread(0, 2 * math.pi, 16)[:-1]]
            m.poly('M_Light_White', *ring)
            m.tube([put(*v) for v in ring], 0.008, GREY, seg=5, closed=True)
        for j in range(6):  # indicator under the lights
            t0 = 0.68 + 0.04 * j
            m.poly('M_Light_White', q(t0, 0.755 - 0.008 * j), q(t0 + 0.04, 0.747 - 0.008 * j),
                   q(t0 + 0.04, 0.765 - 0.008 * j), q(t0, 0.773 - 0.008 * j))
        arm = [q(0.80 + 0.26 * k, 1.08 + 0.16 * k, 0.03) for k in range(4)]  # wiper
        m.tube([put(*v) for v in arm], 0.011, RUBBER, seg=5)
        m.tube([put(*q(1.02 + 0.03 * k, 1.2 + 0.2 * k, 0.022)) for k in range(5)], 0.009, RUBBER, seg=4)
        # mirror camera on a short arm
        a = q(0.30, 2.42, 0.0)
        m.tube([put(*a), put(a[0] + 0.10, a[1] + side_ * 0.10, 2.46)], 0.018, BLACK, seg=6)
        m.slab(a[0] + 0.02, a[0] + 0.24, a[1] + side_ * 0.07, a[1] + side_ * 0.15, 2.22, 2.52, BLACK, bevel=0.025)
    # destination display at the top of the windscreen, with its own slot
    ts = spread(math.pi / 2 - 0.55, math.pi / 2 + 0.55, 10)
    for k, (ta, tb) in enumerate(zip(ts, ts[1:])):
        for za, zb in ((2.44, 2.58), (2.58, 2.72)):
            q = [at(ta, za, 0.012), at(tb, za, 0.012), at(tb, zb, 0.012), at(ta, zb, 0.012)]
            m.quad([put(*v) for v in q], 'M_Display', uvs=[(k * 0.12, za - 2.44), (k * 0.12 + 0.12, za - 2.44),
                                                          (k * 0.12 + 0.12, zb - 2.44), (k * 0.12, zb - 2.44)])
    print('display centre (forward, right, up):', [round(v, 3) for v in at(math.pi / 2, 2.58, 0.02)])
    m.slab(front - 0.6, front - 0.16, -0.62, 0.62, 0.12, 0.30, BLACK, bevel=0.03)
    m.end(back, -1)
    inside.cab_module(m, s0, p)
    m.roof(back + 0.25, s0 - 0.3, vents=2)
    m.bogie(-1.0)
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
    top = inside.HEAD + 0.045
    for c in DOORS:
        s0, s1 = c - DOOR, c + DOOR
        m.side(True, s0, s1, top, TOP, BLACK)
        m.side(True, s0 - 0.02, s1 + 0.02, top, top + 0.03, RUBBER, out=0.01)
        m.slab(c - 0.12, c + 0.12, 1.175, 1.195, 2.32, 2.36, 'M_Light_Red')
    m.end(a, -1, narrow=True)
    m.end(b, 1, narrow=True)
    inside.door_module(m, index, DOORS, DOOR)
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
    inside.middle_module(m)
    m.roof(a + 0.25, -0.55, vents=1)
    m.roof(1.80, b - 0.2, vents=1)
    m.bogie(0)
    m.floor()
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
    zs = [0.22, 0.28, 0.34, 0.42, 0.5, 0.78, 1.02, 1.22] + spread(1.22, 2.8, 12)[1:] + [2.86, 2.92, 3.0, 3.06, 3.10, 3.125, 3.14]

    def cols(z):
        # rear window with rounded top corners; a blue frame all around it
        edge = 0.62 + 1.6 * max(0, z - 2.60) ** 1.5 + 0.25 * max(0, (0.5 - z) / 0.16)
        return columns(0.42, edge)

    def paint(j, z):
        where = zone(j)
        if where == 'front' and 0.34 < z < 2.92:
            return BLACK if z < 1.22 else None if z < 2.54 else GLASS  # dark behind the display
        return None if where == 'side' and WAIST < z < TOP else BLUE
    p = m.nose(-s0, tip, zs, cols, paint, n=3.4, sign=-1, lining=(0.35, 2.84))
    inside.rear_module(m, s0, p)
    for k in (1, -1):  # after tram 8018: slanted lights above, round fog lights below
        def q(t, z, k=k):
            x, y, h = p(t if k > 0 else math.pi - t, z)
            return (x - 0.014, y * 1.004, h)
        for j in range(5):
            t0 = 0.72 + 0.045 * j
            m.poly('M_Light_Red', q(t0, 1.02 - 0.012 * j), q(t0 + 0.045, 1.008 - 0.012 * j), q(t0 + 0.045, 1.06 - 0.012 * j),
                   q(t0, 1.10 - 0.014 * j))
        c = Vector(q(0.93, 0.60))
        ring = [tuple(c + Vector((0, 0.075 * math.cos(x), 0.075 * math.sin(x)))) for x in spread(0, 2 * math.pi, 18)[:-1]]
        m.poly('M_Light_Red', *ring)
        m.tube([put(*v) for v in ring], 0.008, GREY, seg=5, closed=True)
        # the yellow of the side ends in a curve on the blue corner
        g = 1 if k > 0 else -1
        rows = spread(0.22, WAIST, 10)
        for za, zb in zip(rows, rows[1:]):
            ea, eb = [s0 + 0.5 * ((z - 0.22) / 0.8) ** 1.7 for z in (za, zb)]
            wa, wb = g * (half(za) + 0.004), g * (half(zb) + 0.004)
            m.poly(BLUE, (s0 - 0.01, wa, za), (ea, wa, za), (eb, wb, zb), (s0 - 0.01, wb, zb))
    for j in range(4):
        t0 = math.pi / 2 - 0.08 + 0.04 * j
        m.poly('M_Light_Red', *[(x - 0.014, y, z) for x, y, z in (p(t0, 1.30), p(t0 + 0.04, 1.30), p(t0 + 0.04, 1.34), p(t0, 1.34))])
    lo, hi = p(math.pi / 2, 2.56), p(math.pi / 2, 2.78)
    m.quad([put(lo[0] - 0.02, -0.4, lo[2]), put(lo[0] - 0.02, 0.4, lo[2]), put(hi[0] - 0.02, 0.4, hi[2]), put(hi[0] - 0.02, -0.4, hi[2])],
           'M_Display', uvs=[(0, 0), (0.8, 0), (0.8, 0.22), (0, 0.22)])
    m.slab(back + 0.16, back + 0.6, -0.62, 0.62, 0.12, 0.30, BLACK, bevel=0.03)
    m.roof(s0 + 0.3, front - 0.25, vents=2)
    m.bogie(0.4)
    m.floor(back=0.9)
    m.flush()
    return m.collide((2.4, m.L, 3.2), (0, 0, 1.75))


def door_leaf():
    """0.65 x 2.1 m; hinge edge at the origin, the leaf goes towards Blender +X (Unreal -Y); outside is -Y."""
    a = Asset('SM_GTT8000_DoorLeaf', 'Tram', 3000, collision=False)
    w, h = 0.65, 2.1
    x0, x1, z0, z1 = 0.045, w - 0.049, 0.34, h - 0.06  # the pane; the floor of the tram is at 0.30
    for i, mat in enumerate((BLACK, GLASS, RUBBER, YELLOW)):
        assert a.slot(mat) == i
    for size, at in (((x0 - 0.002, 0.03, h), ((x0 + 0.002) / 2, 0, h / 2)), ((w - 0.002 - x1, 0.03, h), ((x1 + w - 0.002) / 2, 0, h / 2)),
                     ((x1 - x0 + 0.01, 0.03, z0), (w / 2, 0, z0 / 2)), ((x1 - x0 + 0.01, 0.03, h - z1), (w / 2, 0, (z1 + h) / 2))):
        a.box(size, at, BLACK, bevel=0.005)
    a.quad([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], CLEAR)
    for size, at in (((0.022, z1 - z0), (x0 + 0.011, (z0 + z1) / 2)), ((0.022, z1 - z0), (x1 - 0.011, (z0 + z1) / 2)),
                     ((x1 - x0, 0.022), (w / 2, z0 + 0.011)), ((x1 - x0, 0.022), (w / 2, z1 - 0.011))):  # dark edge of the pane
        a.box((size[0], 0.008, size[1]), (at[0], -0.004, at[1]), GLASS)
    a.box((0.018, 0.04, h), (w - 0.009, 0, h / 2), RUBBER, bevel=0.004)
    a.box((w - 0.09, 0.004, 0.035), (w / 2, -0.0165, 0.20), YELLOW)
    a.box((0.024, 0.03, 1.0), (0.12, 0.03, 1.15), YELLOW, bevel=0.006)  # inside handrail
    return a


HINGE, BOTTOM, PLUG = 1.23, 0.05, (0.06, 0.105)  # r of the shut leaves, their foot, how far they come out (the two that meet: the second more)


def leaves():
    """(middle of the door, +1 the leaf goes forward from its hinge, -1 backwards) of the four leaves of a door module."""
    return [(d, e) for d in DOORS for e in (1, -1)]


def leaf_at(d, e, opened):
    """Where the leaf is when `opened` (0 to 1), as in Transit/GttTram; in Blender's frame of the module."""
    plug = PLUG[1] if (d, e) == (DOORS[1], 1) else PLUG[0]  # beside each other the two leaves between the doors would be one in the other
    out = plug * min(1, opened / 0.3)
    slide = DOOR * max(0, (opened - 0.3) / 0.7)
    m = Matrix.Translation(put(d - e * DOOR - e * slide, HINGE + out, BOTTOM)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
    return m @ Matrix.Scale(-1, 4, (1, 0, 0)) if e < 0 else m


def check(mods, leaf):
    """The leaves move without touching, people can walk from the doors to the lounge and to the cab, the driver sees out, and from
    inside there is no hole and no back of a face."""
    one = Matrix.Identity(4)
    for m in mods:  # nothing of the inside comes out of the shell
        lining = {i for i, x in enumerate(m.slots) if x in (inside.PANEL, inside.TRIM, inside.FLOOR, inside.CEILING)}
        for v in {v for f in m.bm.faces if f.material_index in lining for v in f.verts}:
            f, r, z = -v.co.y, abs(v.co.x), v.co.z
            assert r < half(z) + 0.003, ('out of the side', m.name, f, v.co.x, z)
            if hasattr(m, 'round'):
                s0, tip, n, sign = m.round
                u = max(0.0, (sign * f - s0) / (tip(z) - s0))
                assert u ** n + (r / half(z)) ** n < 1.01, ('out of the end', m.name, f, v.co.x, z)
    at, s = [], 0.0
    for m in mods:
        at.append(s - m.L / 2)
        s -= m.L + 0.1
    for i in (1, 3):
        t, names = inside.tree((mods[i], one))
        for d, e in leaves():
            for k in range(11):
                b = leaf.bm.copy()
                bmesh.ops.transform(b, matrix=leaf_at(d, e, k / 10), verts=b.verts)
                hit = t.overlap(BVHTree.FromBMesh(b))
                assert not hit, ('a leaf touches', d, e, k, {names[j] for j, _ in hit})
                b.free()
        mods[i].report_doors = []
        for d in DOORS:
            fs = [d + x / 100 for x in range(-70, 71)]
            free = [f for f in fs if all(inside.clear(t, (f, 1.5, z), (f, 0.75, z)) for z in (0.40, 0.8, 1.2, 1.6, 2.1))]
            zs = [z / 100 for z in range(20, 240) if all(inside.clear(t, (d + x, 1.5, z / 100), (d + x, 0.75, z / 100)) for x in (-0.4, 0.0, 0.4))]
            mods[i].report_doors.append(dict(middle_m=d, clear_width_m=round(free[-1] - free[0], 2), floor_m=zs[0], top_m=zs[-1]))
        print(mods[i].name, mods[i].report_doors)
    parts = [(a, Matrix.Translation(put(x, 0, 0))) for m, x in zip(mods, at) for a in (m, m.glass)]
    parts += [(leaf, Matrix.Translation(put(at[i], 0, 0)) @ leaf_at(d, e, 0)) for i in (1, 3) for d, e in leaves()]
    t, names = inside.tree(*parts)
    end, back = at[0] + inside.WALL_F - 0.15, at[4] - 2.0
    for r in (-0.25, 0.0, 0.25):
        for z in (0.5, 1.2, 1.9):
            assert inside.clear(t, (end, r, z), (back, r, z)), ('the aisle is not free', r, z)
    hard, _ = inside.tree(parts[0])
    eye = inside.EYE
    for r in (-0.8, 0.0, 0.8):
        for z in (1.3, 1.75, 2.2):
            assert inside.clear(hard, eye, (4.0, r, z)), ('the driver does not see out', r, z)
    bad = {}
    for x, f in zip(at, ((0.7, 1.9, -1.0, -3.0), (0.0, 1.9, -1.9), (0.0, 2.4), (0.0, 1.9, -1.9), (0.4, -1.8, 2.4))):
        for q in f:
            bad.update(inside.seen_from(t, names, [(x + q, 0.0, 1.65), (x + q, 0.3, 1.0)] if q != 1.9 or x != at[0] else [(x + q, 0.0, 1.72)]))
    where = {}
    for (kind, slot, p), n in bad.items():
        i = min(range(5), key=lambda j: abs(p[0] - at[j]) - LENGTHS[j] / 2)
        where.setdefault((kind, slot, i), []).append((round(p[0] - at[i], 1), p[1], p[2], n))
    for key, places in sorted(where.items(), key=str):
        print('SEEN', key, sum(p[3] for p in places), places[:6])
    assert sum(bad.values()) < 10 and not any(k[0] == 'hole' for k in bad), 'holes or backs of faces seen from inside'  # a few grazing rays are fine


def show(asset, matrix):
    out = []
    for ob in asset._objects(False):
        ob.matrix_world = matrix
        bpy.context.scene.collection.objects.link(ob)
        out.append(ob)
    return out


def main():
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    clear_glass()
    mods, leaf = [cab(), doors(1), middle(), doors(3), rear()], door_leaf()
    for m in mods:
        used = {f.material_index for f in m.bm.faces}
        assert used == set(range(len(m.slots))), ('empty slots', m.name, [x for i, x in enumerate(m.slots) if i not in used])
    check(mods, leaf)
    models = [x for m in mods for x in (m, m.glass)] + [leaf]
    if 'dry' not in words:
        for a in models:
            a.export()
        for i in (1, 3):
            mods[i].report['doorways'] = mods[i].report_doors
        nt.write_qa('A3', models)
    s, middles, swing = 14.0, [], []
    for i, m in enumerate(mods):
        c = s - m.L / 2
        middles.append(c)
        show(m, Matrix.Translation(put(c, 0, 0)))
        show(m.glass, Matrix.Translation(put(c, 0, 0)))
        if i in (1, 3):
            swing += [(ob, c, d, e) for d, e in leaves() for ob in show(leaf, Matrix.Translation(put(c, 0, 0)) @ leaf_at(d, e, 0))]
        s -= m.L + 0.1
    ground = Asset('Sample_Street', 'none', 10 ** 6, collision=False)
    ground.box((7, 60, 0.05), (0, 0, -0.03), 'M_Luserna_Stone')
    for r in (-0.7225, 0.7225):
        ground.box((0.07, 60, 0.03), (r, 0, -0.012), GREY)
    ground.place()
    if 'dry' not in words:
        nt.save('GTT8000')
    if 'none' in words:
        return
    k, samples = (0.6, 8) if 'draft' in words else (1.0, 24)
    wanted = [w for w in words if w not in ('draft', 'dry')]
    nt.studio(put(6, 0, 1.6), put(21.5, 9.0, 1.7), 40)
    scene = bpy.context.scene
    scene.cycles.transparent_max_bounces = 24
    lit = next(n for n in bpy.data.materials['M_Light_White'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')  # as the game does
    lit.inputs['Emission Color'].default_value, lit.inputs['Emission Strength'].default_value = (1, 0.97, 0.9, 1), 1.5
    for i, c in enumerate(middles):  # the ceiling's lamps, only for the pictures
        for f in ((-2.4, -0.2) if i == 0 else (-1.4, 1.4)):
            light = bpy.data.lights.new('Lamp', 'AREA')
            light.energy, light.size = 16, 1.2
            ob = bpy.data.objects.new('Lamp', light)
            ob.location = put(c + f, 0, 2.55)
            scene.collection.objects.link(ob)
    c = middles
    shots = {  # name: (how open the doors are, target, eye, lens, size)
        'Front': (0, (6, 0, 1.6), (21.5, 9.0, 1.7), 40, (1400, 800)), 'Side': (1, (0, 0, 1.9), (0, 27, 3.2), 38, (1500, 480)),
        'Rear': (0, (-9, 0, 1.6), (-21, 7.5, 2.4), 40, (1000, 650)),
        'Door': (1, (c[1] + 0.1, -0.4, 1.3), (c[1] + 1.1, 4.6, 1.65), 26, (1200, 900)),
        'Inside': (0, (c[4], -0.05, 1.25), (c[1] + 1.9, 0.28, 1.85), 20, (1200, 900)),
        'Lounge': (0, (c[4] - 3.0, 0.0, 1.1), (c[4] + 2.6, 0.12, 1.85), 22, (1200, 900)),
        'Cabin': (0, (c[0] + 3.4, 0.0, 1.45), (c[0] - 1.9, 0.05, 1.85), 22, (1200, 900)),
        'Driver': (0, (c[0] + 3.5, 0.0, 1.30), (c[0] + inside.EYE[0], 0.0, inside.EYE[2]), 17, (1200, 800))}
    for name, (opened, target, eye, lens, size) in shots.items():
        if wanted and name not in wanted:
            continue
        for ob, x, d, e in swing:
            ob.matrix_world = Matrix.Translation(put(x, 0, 0)) @ leaf_at(d, e, opened)
        nt.camera(put(*target), put(*eye), lens)
        scene.camera.data.clip_start = 0.02
        nt.render(nt.ART / 'renders' / ('A3_Tram_' + name + '.jpg'), (round(size[0] * k), round(size[1] * k)), samples)


if __name__ == '__main__':
    main()
