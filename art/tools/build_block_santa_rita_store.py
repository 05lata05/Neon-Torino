"""The former department store on piazza Santa Rita: the brown block with the dark crown and the hanging concrete fins.

    blender --background --python art/tools/build_block_santa_rita_store.py                  (files and pictures)
    blender ... -- draft FOLDER                                            (small pictures in FOLDER, nothing else written)

Real data, OpenStreetMap: the outline (way 288835310, commercial, 4 levels), which shares its west corner with the lower
way 288835311 (3 levels).
From one photo (Wikimedia Commons, "Torino 07-2012 - panoramio (4).jpg", CC BY 3.0; looked at and measured, not copied),
taken from the east: it shows the short east front, the north side for about 22 m and the south side almost edge on. The
camera was solved on the corners of the outline (it fits within 3 pixels), and everything below was measured with it:
crown from 17.3 to 19.4 m in horizontal boards, 1.05 m out of the walls; upright walls (the building seems to open upwards
only because of the crown) in red-brown upright ribs; concrete fins 0.3 m wide from the crown down to 12.9 m, four on the
front, one every 1.85 m on the sides; between them on the sides a strip of windows under the crown and, lower, two rows
of slit windows at 8 and 12.4 m; pale joints under the front fins; the dark canopy 1.2 m deep that steps up and down in
chamfers over each pair of shop windows (one every 7.4 m); shop windows with chamfered top, grey stone pillars; red
panels over the windows of the front and of the first north bay; two air conditioners on the north canopy.
The scale comes from the outline taken as the line of the walls: if it were the edge of the crown instead, the whole
building would be 14% lower (16.6 m). No measured height was available.
From the aerial views of Google Earth (looked at only: nothing copied, nothing measured to the centimetre): the south side
towards the piazza, with 21 fins and two rows of 21 slit windows, six canopies and shop windows alternately three and four
fins wide, a wine-red panel over the fifth from the east and dark ones over the others, doors in the second and third; the
pale tops of the canopies and of the coping; more air conditioners along the north side; on the flat roof a low plant room
in two parts along the west edge, and near the north edge a machine with its bent air duct.
Two times are mixed on purpose: the red panels on the east front and the first north bay are those of 2012, dark today.
Invented details (no source shows them): the north side beyond the first 22 m and its ground floor beyond the third bay,
which repeat the same rhythm (the aerial view shows fins and crown there, but the crown may step back in the last third);
its service door; which panes are doors and how they are divided; the west walls in grey plaster with their slits;
sizes of what stands on the roof; the glass strip behind the south fins; how deep glass and ribs are set.
The signs are left out, those of 2012 and those of today, and so is the dark patch that covered an old one on the red
panels. The ground floor cannot be entered.

Frame: x along the east front from its south to its north corner, y into the building (west), z = 0 the sidewalk; pivot
on the outline in the middle of the east front.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

NAME = 'SM_Block_Santa_Rita_Store'
# the outline, [east, south]: east front first, then north side, west walls, south side
SOUTH_EAST, NORTH_EAST, NORTH_WEST = (-13.2, -71.64), (-12.74, -79.71), (-50.11, -97.3)
RING = [SOUTH_EAST, NORTH_EAST, NORTH_WEST, (-56.95, -84.31), (-59.66, -79.15), (-56.66, -70.87), (-51.58, -56.88)]
C = ((SOUTH_EAST[0] + NORTH_EAST[0]) / 2, (SOUTH_EAST[1] + NORTH_EAST[1]) / 2)
WIDE = math.dist(SOUTH_EAST, NORTH_EAST)
ALONG = ((NORTH_EAST[0] - SOUTH_EAST[0]) / WIDE, (NORTH_EAST[1] - SOUTH_EAST[1]) / WIDE)  # the model's +X
FRONT = (-ALONG[1], ALONG[0])
INSIDE = (-35.0, -77.0)

CLAD, GROOVE, CROWN, SOFFIT = 'M_Brick_Turin', 'M_Porphyry_Cobbles', 'M_Panel_Dark', 'M_Concrete_Stadium'
FIN, PILLAR, GLASS, PANELS = 'M_Concrete_Stadium', 'M_Roof_Flat', 'M_Glass_Dark', {'red': 'M_Cloth_Red', 'wine': 'M_Cloth_Wine', 'dark': 'M_Panel_Dark'}
WHITE, GREY, BLIND, BLACK = 'M_Paint_White', 'M_Metal_Grey', 'M_Cloth_Grey', 'M_Metal_Black'
PLASTER, FLAT = 'M_Plaster_Grey', 'M_Roof_Flat'

CROWN_Z, OUT, BOARDS = (17.29, 19.38), 1.05, 9
ROOF = 18.9
FIN_Z, FIN_W, FIN_D, STEP = 12.92, 0.30, 0.33, 1.85
FRONT_FINS = (0.69, 2.94, 5.18, 7.44)
SLITS = ((8.0, 8.59), (12.41, 12.96))
SLIT_W, FIRST_FIN, FIRST_SLIT = 0.57, 0.70, 1.60
STRIP = 16.2                       # sill of the windows under the crown
SHOP, SHOP_TOP = 3.25, 3.86        # top of the pillars, top of the shop windows
DEEP = 0.25
CANOPY_OUT, LOW, HIGH = 1.2, (4.22, 4.48), (5.03, 5.31)
BAY, BAYS = 7.4, 5                 # north side: a bay every four fins
SOUTH_STEP = 1.92                  # south side: 21 fins; its bays, from the east, are three and four fins wide in turn
SOUTH_BAYS = [(0.78 + SOUTH_STEP * a, 0.78 + SOUTH_STEP * b) for a, b in ((0, 3), (3, 7), (7, 10), (10, 14), (14, 17), (17, 21))]
RIB = 3.0 / 39                     # one course of the brick texture, turned upright


def local(p):
    d = (p[0] - C[0], p[1] - C[1])
    return d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1])


PTS = [local(p) for p in RING]


class Wall:
    """A wall of the outline seen from outside: u from its left end, z up, d out of it. `turned`: u from the right end."""

    def __init__(self, i, turned=False):
        p, q = PTS[i], PTS[(i + 1) % len(PTS)]
        self.length = math.dist(p, q)
        t = ((q[0] - p[0]) / self.length, (q[1] - p[1]) / self.length)
        self.n = (t[1], -t[0])
        self.o, self.t = (q, (-t[0], -t[1])) if turned else (p, t)

    def p(self, u, z, d=0.0):
        return self.o[0] + self.t[0] * u + self.n[0] * d, self.o[1] + self.t[1] * u + self.n[1] * d, z

    def dir(self, u=0.0, z=0.0, d=0.0):
        return self.t[0] * u + self.n[0] * d, self.t[1] * u + self.n[1] * d, z


class Skin:
    """Many polygons with their own UVs, merged at the end: one call to the asset per material."""

    def __init__(self):
        self.parts = {}

    def add(self, pts, out, mat, uvs=None):
        """Flat polygon that looks towards `out`; uvs in metres, by default along its own upright plane."""
        pts = [Vector(p) for p in pts]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
        if uvs is None:
            right = Vector((0, 0, 1)).cross(n)
            right = right.normalized() if right.length > 0.2 else Vector((1, 0, 0))
            up = n.cross(right)
            uvs = [(p.dot(right), p.dot(up)) for p in pts]
        if n.dot(Vector(out)) < 0:
            pts, uvs = pts[::-1], uvs[::-1]
        self.parts.setdefault(mat, []).append((pts, uvs))

    def rect(self, w, u, z, d, mat):
        """Upright rectangle parallel to a wall."""
        self.add([w.p(u[0], z[0], d), w.p(u[1], z[0], d), w.p(u[1], z[1], d), w.p(u[0], z[1], d)], w.dir(d=1), mat)

    def box(self, w, u, z, d, mat, back=False):
        """Box along a wall; without `back` the face towards the wall is left out."""
        self.rect(w, u, z, d[1], mat)
        for v, s in ((u[0], -1), (u[1], 1)):
            self.add([w.p(v, z[0], d[0]), w.p(v, z[0], d[1]), w.p(v, z[1], d[1]), w.p(v, z[1], d[0])], w.dir(u=s), mat)
        for v, s in ((z[0], -1), (z[1], 1)):
            self.add([w.p(u[0], v, d[0]), w.p(u[1], v, d[0]), w.p(u[1], v, d[1]), w.p(u[0], v, d[1])], (0, 0, s), mat)
        if back:
            self.add([w.p(u[0], z[0], d[0]), w.p(u[1], z[0], d[0]), w.p(u[1], z[1], d[0]), w.p(u[0], z[1], d[0])], w.dir(d=-1), mat)

    def flush(self, a):
        for mat, faces in self.parts.items():
            b = nt.bmesh.new()
            layer = b.loops.layers.uv.new('u')
            for pts, uvs in faces:
                f = b.faces.new([b.verts.new(p) for p in pts])
                for loop, uv in zip(f.loops, uvs):
                    loop[layer].uv = uv
            a._add(b, mat, None, smooth=False, uv='keep')


def offset(ds):
    """The outline moved outwards by ds[i] on wall i: the lines of two walls meet again at each corner."""
    out = []
    for i, p in enumerate(PTS):
        w, v = Wall(i - 1 if i else len(PTS) - 1), Wall(i)
        det = w.n[0] * v.n[1] - w.n[1] * v.n[0]
        a, b = ds[i - 1], ds[i]
        if abs(det) < 0.05:  # two walls in one line
            out.append((p[0] + v.n[0] * b, p[1] + v.n[1] * b))
        else:
            out.append((p[0] + (a * v.n[1] - b * w.n[1]) / det, p[1] + (b * w.n[0] - a * v.n[0]) / det))
    return out


# ---- walls ----

def ribs(s, w, z1, bottom, holes):
    """Cladding in upright ribs with a V groove between them, from bottom(u) to z1; holes = (u0, u1, z0, z1) on the grid."""
    n = round(w.length / RIB)
    k = w.length / n
    g, deep = 0.019, 0.022
    for i in range(n):
        u0, u1 = i * k, (i + 1) * k
        mid = (u0 + u1) / 2
        cuts = sorted((h[2], h[3]) for h in holes if h[0] < mid < h[1])
        spans, z = [], None
        for lo, hi in cuts:
            spans.append((z, lo))
            z = hi
        spans.append((z, z1))
        line = ((u0, -deep), (u0 + g, 0.0), (u1 - g, 0.0), (u1, -deep))
        for (ua, da), (ub, db) in zip(line, line[1:]):
            # the brick texture lies on its side, one course per rib and stretched along it; a greyer pink in the grooves
            v, rib = [(i + 0.5) * RIB + (x - mid) * 1.9 for x in (ua, ub)], da == db
            for lo, hi in spans:
                za, zb = (bottom(ua), bottom(ub)) if lo is None else (lo, lo)
                pts = [w.p(ua, za, da), w.p(ub, zb, db), w.p(ub, hi, db), w.p(ua, hi, da)]
                s.add(pts, w.dir(d=1), CLAD if rib else GROOVE, [(y * 0.4, x) for y, x in ((za, v[0]), (zb, v[1]), (hi, v[1]), (hi, v[0]))])


def snap(w, u):
    k = w.length / round(w.length / RIB)
    return round(u / k) * k


def slit(s, w, u0, u1, z0, z1, mat=CLAD, sill=True):
    """Slit window: reveal 18 cm deep, dark glass, thin frame, pale sill."""
    d0, d1 = -0.022, -0.18
    for u, o in ((u0, 1), (u1, -1)):
        s.add([w.p(u, z0, d0), w.p(u, z1, d0), w.p(u, z1, d1), w.p(u, z0, d1)], w.dir(u=o), mat)
    for z, o in ((z0, 1), (z1, -1)):
        s.add([w.p(u0, z, d0), w.p(u1, z, d0), w.p(u1, z, d1), w.p(u0, z, d1)], (0, 0, o), mat)
    s.rect(w, (u0, u1), (z0, z1), d1, GLASS)
    for u, z in (((u0, u0 + 0.04), (z0, z1)), ((u1 - 0.04, u1), (z0, z1)), ((u0, u1), (z1 - 0.04, z1)), ((u0, u1), (z0, z0 + 0.04))):
        s.rect(w, u, z, d1 + 0.02, BLACK)
    if sill:
        s.box(w, (u0 - 0.02, u1 + 0.02), (z0 - 0.035, z0), (d1, 0.03), SOFFIT)


def shop_bottom(bays):
    """Lower edge of the cladding: the top of the pillars, and the chamfered top of the shop windows."""
    def z(u):
        for u0, u1 in bays:
            if u0 < u < u1:
                return SHOP + (SHOP_TOP - SHOP) * min(1.0, (u - u0) / 0.8, (u1 - u) / 0.8)
        return SHOP
    return z


def pillar(s, w, u0, u1, joints=()):
    """Grey stone slabs between two shop windows, open joints between the slabs, a low plinth."""
    edges = [u0, *joints, u1]
    for a, b in zip(edges, edges[1:]):
        s.rect(w, (a + (0.012 if a != u0 else 0), b - (0.012 if b != u1 else 0)), (-0.1, SHOP), 0.0, PILLAR)
    for u in joints:
        s.rect(w, (u - 0.012, u + 0.012), (-0.1, SHOP), -0.02, BLACK)
    s.add([w.p(u0, SHOP, 0), w.p(u1, SHOP, 0), w.p(u1, SHOP, -0.03), w.p(u0, SHOP, -0.03)], (0, 0, 1), PILLAR)


def shop(s, w, u0, u1, kind, panes=2, doors=()):
    """Shop window between two pillars. kind: colour of the panel in its chamfered top, or 'blind' for pale blinds behind glass;
    doors: the panes that are glass doors, two leaves each."""
    d = -DEEP
    c0, c1, top = u0 + 0.8, u1 - 0.8, SHOP_TOP
    around = [(u0, -0.1), (u0, SHOP), (c0, top), (c1, top), (u1, SHOP), (u1, -0.1)]
    for (a, za), (b, zb) in zip(around, around[1:]):
        inward = w.dir(u=(u0 + u1) / 2 - (a + b) / 2, z=1.0 - (za + zb) / 2)
        s.add([w.p(a, za, 0), w.p(b, zb, 0), w.p(b, zb, d), w.p(a, za, d)], inward, PILLAR if a == b else CLAD)
    s.add([w.p(u, z, d) for u, z in around], w.dir(d=1), GLASS)
    panel = PANELS.get(kind)
    frame, head, post = WHITE if kind == 'red' else GREY, 2.5 if panel else 2.75, 0.135
    s.box(w, (u0, u1), (-0.1, 0.1), (d, -0.03), PILLAR)
    cuts = [u0 - post + (u1 - u0 + 2 * post) * k / panes for k in range(panes + 1)]
    for m in cuts[1:-1]:
        s.box(w, (m - post, m + post), (0.1, 2.87 if panel else top), (d, -0.08), GREY)
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        a, b = a + post, b - post
        for u, z in (((a, a + 0.06), (0.1, head)), ((b - 0.06, b), (0.1, head)), ((a, b), (0.1, 0.2)), ((a, b), (head - 0.08, head))):
            s.box(w, u, z, (d, d + 0.07), frame)
        if k in doors:  # two leaves with their handles
            m = (a + b) / 2
            s.box(w, (m - 0.05, m + 0.05), (0.1, head), (d, d + 0.07), GREY)
            for h in (m - 0.12, m + 0.12):
                s.box(w, (h - 0.015, h + 0.015), (0.85, 1.35), (d + 0.03, d + 0.11), WHITE)
        if not panel:
            x, y = max(a, c0), min(b, c1)
            ring = [(a, head), (b, head), (b, SHOP if k == panes - 1 else top), (y, top), (x, top), (a, top if k else SHOP)]
            ring = [q for i, q in enumerate(ring) if math.dist(q, ring[i - 1]) > 1e-6]
            s.add([w.p(u, z, d + 0.03) for u, z in ring], w.dir(d=1), BLIND)
    if panel:
        s.box(w, (u0, u1), (2.87, 3.08), (d, 0.03), BLACK)
        ring = [(u0, 3.08), (u1, 3.08), (u1, SHOP - 0.06), (c1, top - 0.03), (c0, top - 0.03), (u0, SHOP - 0.06)]
        s.add([w.p(u, z, 0.02) for u, z in ring], w.dir(d=1), panel)
        s.rect(w, (u0, u1), (2.5, 2.87), d + 0.03, BLACK)


def front(s):
    w = Wall(0)
    bay = (1.12, 7.19)
    ribs(s, w, CROWN_Z[0], shop_bottom([bay]), [])
    pillar(s, w, 0, bay[0], (0.45,))
    pillar(s, w, bay[1], w.length, (w.length - 0.25,))
    shop(s, w, *bay, 'red')
    for u in FRONT_FINS:
        s.box(w, (u - FIN_W / 2, u + FIN_W / 2), (FIN_Z, CROWN_Z[0]), (0, FIN_D), FIN)
        s.box(w, (u - 0.01, u + 0.01), (4.45 if u in FRONT_FINS[::3] else 5.3, FIN_Z), (-0.02, 0.002), SOFFIT)  # the pale joints
    for u in (0.66, 7.9):  # two round fittings low on the wall
        s.box(w, (u - 0.05, u + 0.05), (5.68, 5.78), (-0.02, 0.07), GREY)


def side(s, w, step, bays, shops):
    """A long side, u from the corner with the east front."""
    n = int((w.length - FIRST_SLIT) / step) + 1
    holes = []
    for k in range(n):
        u = FIRST_SLIT + step * k
        u0 = snap(w, u - SLIT_W / 2)
        u1 = snap(w, u0 + SLIT_W)
        if u1 < w.length - 0.3:
            holes += [(u0, u1, *z) for z in SLITS]
    for h in holes:
        slit(s, w, *h)
    fins = [u for u in (FIRST_FIN + step * k for k in range(n)) if u < w.length - 0.3]
    strip = (snap(w, fins[0]), snap(w, fins[-1]))
    ribs(s, w, CROWN_Z[0], shop_bottom(bays), holes + [(*strip, STRIP, CROWN_Z[0])])
    # the windows under the crown, behind the fins
    d = -0.3
    s.rect(w, strip, (STRIP, CROWN_Z[0]), d, GLASS)
    s.box(w, strip, (STRIP - 0.05, STRIP), (d, 0.03), SOFFIT)
    for u in fins:
        s.box(w, (u - FIN_W / 2, u + FIN_W / 2), (FIN_Z, CROWN_Z[0]), (0, FIN_D), FIN)
        s.box(w, (u - 0.1, u + 0.1), (STRIP, CROWN_Z[0]), (d, 0.0), FIN)
    for a, b in zip(fins, fins[1:]):
        m = (a + b) / 2
        s.box(w, (m - 0.03, m + 0.03), (STRIP, CROWN_Z[0]), (d, d + 0.06), BLACK)
    # ground floor
    pillar(s, w, 0, bays[0][0], (0.35,))
    for k, (bay, (kind, panes, doors)) in enumerate(zip(bays, shops)):
        shop(s, w, *bay, kind, panes, doors)
        if k + 1 < len(bays):
            a, b = bay[1], bays[k + 1][0]
            pillar(s, w, a, b, (a + 0.6, b - 0.6) if b - a > 1.5 else ())
    a, b = bays[-1][1], w.length
    pillar(s, w, a, b, (a + 0.6, b - 0.9) if b - a > 3 else ())
    if b - a > 3:  # service door
        u = a + 1.0
        s.box(w, (u, u + 1.5), (0.02, 2.3), (0, 0.03), GREY)
        s.box(w, (u + 0.745, u + 0.755), (0.02, 2.3), (0, 0.034), BLACK)


def canopy_line(u_end, bays):
    """Path of the canopy along a wall: (u, 0 low or 1 high)."""
    line = []
    for a, b in bays:
        line += [(a, 0), (a + 0.76, 1), (b - 0.77, 1), (b, 0)]
    return [p for p in line if p[0] < u_end]


def canopy(s, north, south):
    """The dark band that steps over the shop windows, all around the three street walls."""
    east = Wall(0)
    last = offset([CANOPY_OUT, CANOPY_OUT, 0, 0, 0, 0, CANOPY_OUT])
    path = []  # inner point, outer point, level
    steps = [(0.94 + BAY * k, 7.24 + BAY * k) for k in range(BAYS)]
    piazza = [(a + 0.3, b - 0.3) for a, b in SOUTH_BAYS]
    for w, line in ((south, canopy_line(south.length, piazza)[::-1]), (east, canopy_line(east.length, [(1.27, 7.1)])), (north, canopy_line(north.length, steps))):
        rows = [(w.p(u, 0)[:2], w.p(u, 0, CANOPY_OUT)[:2], k) for u, k in line]
        if w is south:
            path += [(PTS[6], last[6], 0), *rows, (PTS[0], last[0], 0)]
        elif w is east:
            path += [*rows, (PTS[1], last[1], 0)]
        else:
            path += [*rows, (PTS[2], last[2], 0)]
    for (i0, o0, a), (i1, o1, b) in zip(path, path[1:]):
        za, zb = (HIGH if a else LOW), (HIGH if b else LOW)
        mid = Vector((o0[0] + o1[0] - i0[0] - i1[0], o0[1] + o1[1] - i0[1] - i1[1], 0))
        s.add([(*o0, za[0]), (*o1, zb[0]), (*o1, zb[1]), (*o0, za[1])], mid, CROWN)
        s.add([(*i0, za[1]), (*i1, zb[1]), (*o1, zb[1]), (*o0, za[1])], (0, 0, 1), PILLAR)
        s.add([(*i0, za[0]), (*i1, zb[0]), (*o1, zb[0]), (*o0, za[0])], (0, 0, -1), PILLAR if a != b else CROWN)
    for (i, o, _k), out in ((path[0], -1), (path[-1], 1)):
        d = (Wall(6).t if out < 0 else Wall(1).t)
        s.add([(*i, LOW[0]), (*o, LOW[0]), (*o, LOW[1]), (*i, LOW[1])], (d[0] * out, d[1] * out, 0), CROWN)


def crown(s):
    """Dark metal boards, each one lapping over the next; grey soffit; coping, parapet and roof."""
    street = (6, 0, 1)
    z0, z1 = CROWN_Z
    high = (z1 - z0) / BOARDS

    def ring(d, west=0.0):
        return offset([d if i in street else west for i in range(7)])
    face_, back = ring(OUT), ring(OUT - 0.018)
    for i in street:
        j, n = (i + 1) % 7, (*Wall(i).n, 0)
        for k in range(BOARDS):
            lo, hi = z0 + high * k, z0 + high * (k + 1)
            s.add([(*face_[i], lo), (*face_[j], lo), (*back[j], hi), (*back[i], hi)], n, CROWN)
            if k:
                s.add([(*face_[i], lo), (*face_[j], lo), (*back[j], lo), (*back[i], lo)], (0, 0, -1), CROWN)
        s.add([(*PTS[i], z0), (*PTS[j], z0), (*face_[j], z0), (*face_[i], z0)], (0, 0, -1), CROWN)
    for i, o in ((6, -1), (2, 1)):  # the two ends, over the neighbours
        t = Wall(6 if i == 6 else 1).t
        s.add([(*PTS[i], z0), (*face_[i], z0), (*back[i], z1), (*PTS[i], z1)], (t[0] * o, t[1] * o, 0), CROWN)
    edge, inner = ring(OUT + 0.015, 0.02), ring(OUT - 0.3, -0.25)
    for i in range(7):
        j, n = (i + 1) % 7, (*Wall(i).n, 0)
        s.add([(*edge[i], z1 - 0.06), (*edge[j], z1 - 0.06), (*edge[j], z1 + 0.02), (*edge[i], z1 + 0.02)], n, CROWN)
        s.add([(*edge[i], z1 + 0.02), (*edge[j], z1 + 0.02), (*inner[j], z1 + 0.02), (*inner[i], z1 + 0.02)], (0, 0, 1), SOFFIT)
        s.add([(*inner[i], ROOF), (*inner[j], ROOF), (*inner[j], z1 + 0.02), (*inner[i], z1 + 0.02)], (-n[0], -n[1], 0), PLASTER)
    s.add([(*p, ROOF) for p in inner], (0, 0, 1), FLAT)


def west(s):
    """The walls towards the neighbours and the courtyard: plain plaster, slit windows only over the courtyard."""
    for i in (2, 3, 4, 5):
        w = Wall(i)
        holes = []
        if i in (3, 4):
            n = int((w.length - 1.0) / STEP)
            first = (w.length - (n - 1) * STEP) / 2
            holes = [(first + STEP * k - SLIT_W / 2, first + STEP * k + SLIT_W / 2) for k in range(n)]
        z = -0.1
        for lo, hi in (*SLITS, (CROWN_Z[1], None)):
            s.rect(w, (0, w.length), (z, lo), 0.0, PLASTER)
            if hi is None:
                break
            u = 0.0
            for a, b in [*holes, (w.length, w.length)]:
                s.rect(w, (u, a), (lo, hi), 0.0, PLASTER)
                u = b
            for a, b in holes:
                slit(s, w, a, b, lo, hi, PLASTER)
                s.box(w, (a, b), (hi - 0.001, hi), (-0.022, 0.0), PLASTER)
            z = hi


def air_conditioners(s, w):
    for u in (5.6, 9.1, 17.9, 20.3):
        z0, d = 5.45, (0.25, 0.62)
        s.box(w, (u, u + 0.95), (z0, z0 + 1.2), d, WHITE, back=True)
        for z in (z0 + 0.32, z0 + 0.88):  # the two fans
            ring = [(u + 0.5 + 0.25 * math.cos(t * math.pi / 6), z + 0.25 * math.sin(t * math.pi / 6)) for t in range(12)]
            s.add([w.p(x, y, d[1] + 0.006) for x, y in ring], w.dir(d=1), BLACK)
        for x in (u + 0.12, u + 0.8):
            s.box(w, (x, x + 0.05), (z0 - 0.06, z0), (0.0, d[1]), GREY)


def on_the_roof(s):
    """The plant room in two parts along the west edge, the machine with its bent duct near the north edge."""
    w = Wall(2)
    for u, deep, high in (((2.3, 11.0), 2.9, 2.6), ((11.0, 20.2), 2.1, 2.3)):
        s.box(w, u, (ROOF, ROOF + high), (-deep, -0.27), 'M_Plaster_White', back=True)
        s.box(w, (u[0] - 0.15, u[1] + 0.1), (ROOF + high, ROOF + high + 0.12), (-deep - 0.25, -0.2), PILLAR, back=True)
    for u in (4.6, 13.2):
        s.box(w, (u, u + 0.9), (ROOF, ROOF + 2.0), (-(2.9 if u < 11 else 2.1) - 0.03, -1.0), GREY, back=True)

    def duct(line, wide, high, mat):
        """Square duct along [east, south] points, lying on low feet."""
        pts = [Vector(local(p)) for p in line]
        rows = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            rows.append((p + Vector((-d.y, d.x)) * wide / 2, p - Vector((-d.y, d.x)) * wide / 2))
        z0, z1 = ROOF + 0.15, ROOF + 0.15 + high
        for (a, b), (c, d) in zip(rows, rows[1:]):
            for p, q, o in ((a, c, a - b), (b, d, b - a)):
                s.add([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], (*o, 0), mat)
            s.add([(*a, z1), (*c, z1), (*d, z1), (*b, z1)], (0, 0, 1), mat)
        for (a, b), o in ((rows[0], pts[0] - pts[1]), (rows[-1], pts[-1] - pts[-2])):
            s.add([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], (*o, 0), mat)
    duct([(-22.9, -79.0), (-24.6, -79.9), (-26.2, -80.8)], 2.4, 1.1, GREY)
    duct([(-26.2, -80.8), (-33.6, -84.6)], 3.6, 1.7, PLASTER)
    duct([(-33.6, -84.6), (-35.4, -85.5)], 3.2, 1.45, 'M_Plaster_Red')
    duct([(-35.4, -85.5), (-38.0, -86.5), (-40.2, -87.0), (-41.8, -87.9), (-42.9, -89.3), (-43.4, -91.2)], 2.6, 1.3, 'M_Paint_Silver')


def store():
    a, s = Asset(NAME, 'Landmarks', 60000), Skin()
    north, south = Wall(1), Wall(6, turned=True)
    front(s)
    side(s, north, STEP, [(0.97 + BAY * k, 6.6 + BAY * k) for k in range(BAYS)], [('red', 2, ())] + [('blind', 2, ())] * 4)
    side(s, south, SOUTH_STEP, [(a + 0.4, b - 0.4) for a, b in SOUTH_BAYS],
         [('dark', 2, ()), ('dark', 3, (0,)), ('dark', 2, (0,)), ('dark', 3, ()), ('wine', 2, ()), ('dark', 3, ())])
    canopy(s, north, south)
    crown(s)
    west(s)
    air_conditioners(s, north)
    on_the_roof(s)
    s.flush(a)
    # collision: the whole volume, the crown and the canopy as convex shapes (the outline has two walls in one line: one point less)
    corners = [0, 1, 2, 3, 4, 6]
    wide = offset([OUT if i in (6, 0, 1) else 0 for i in range(7)])
    a.collide_hull([(*PTS[i], z) for i in corners for z in (0.0, CROWN_Z[0])])
    a.collide_hull([(*wide[i], z) for i in corners for z in (CROWN_Z[0] + 0.001, CROWN_Z[1])])
    hood = offset([CANOPY_OUT if i in (6, 0, 1) else 0 for i in range(7)])
    a.collide_hull([(*hood[i], z) for i in corners for z in (LOW[0], LOW[1])])
    return a


# ---- pictures ----

def sky(east, south, up):
    """The sun towards [east, south, up]."""
    d = Vector((*[v - w for v, w in zip(local((C[0] + east, C[1] + south)), (0, 0))], up))
    bpy.data.objects['Studio_Sun'].rotation_euler = d.to_track_quat('Z', 'Y').to_euler()


PHOTO = dict(eye=(21.83, -82.61), yaw=163.6, pitch=12.31, lens=32.06, roll=-0.013)  # solved on the photo


def photo_camera():
    x, y = local(PHOTO['eye'])
    e, p = math.radians(PHOTO['yaw']), math.radians(PHOTO['pitch'])
    tx, ty = local((PHOTO['eye'][0] + math.cos(e), PHOTO['eye'][1] + math.sin(e)))
    eye = Vector((x, y, 1.6))
    nt.camera(eye + Vector((tx - x, ty - y, math.tan(p))), eye, PHOTO['lens'])
    cam = bpy.context.scene.camera
    cam.rotation_euler = (cam.rotation_euler.to_matrix() @ nt.Matrix.Rotation(PHOTO['roll'], 3, 'Z')).to_euler()


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    draft = Path(args[1]) if args[:1] == ['draft'] else None
    nt.reset()
    a = store()
    print('triangles', sum(len(f.verts) - 2 for f in a.bm.faces))
    print('placement', dict(at=[round(v, 2) for v in C], front=[round(v, 4) for v in FRONT], replaces=list(INSIDE)))
    if not draft:
        a.export()
        nt.write_qa('A7_Block_Santa_Rita_Store', [a])
    a.place()
    if not draft:
        nt.save('Block_Santa_Rita_Store')
    nt.studio((0, 0, 0), (0, -40, 5), 30, strength=0.6)
    sky(0.737 * 0.489, 0.676 * 0.489, 0.872)  # 7 July 2012, 12:02, the hour of the photo
    small = draft is not None
    folder, samples = draft or nt.ART / 'renders', 12 if small else 24
    photo_camera()
    nt.render(folder / 'A7_Block_Santa_Rita_Store_Photo.jpg', (600, 800) if small else (960, 1280), samples)
    nt.camera((*local((-33, -66)), 8.6), (*local((-20, -36)), 1.7), 20)
    nt.render(folder / 'A7_Block_Santa_Rita_Store_South.jpg', (800, 500) if small else (1280, 800), samples)
    if small:
        nt.camera((*local((-38, -78)), 8), (*local((25, -20)), 62), 30)
        nt.render(folder / 'check_above.jpg', (800, 500), samples)
        nt.camera((*local((-20, -83)), 3.2), (*local((-14, -93)), 1.7), 20)
        nt.render(folder / 'check_north.jpg', (800, 500), samples)


if __name__ == '__main__':
    main()
