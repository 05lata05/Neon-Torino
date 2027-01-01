"""Via Gorizia 130-134, corner of via Filadelfia: the brick block of flats on pillars (Santa Rita).

    blender --background --python art/tools/build_block_via_gorizia.py [-- view ...]     (a list of views: only the pictures; `none`: only the files)

Real data, OpenStreetMap (metres [east, south] from the export's origin): the outline (way 182810420), 8 levels, brick colour
#bb7766, flat roof, house numbers 130, 132, 134 along the long front; the 6-level neighbour (way 242182364) against its north-west end.
How the building was identified, from the photo "Torino 07-2012 - panoramio (7).jpg" (Wikimedia Commons, CC BY 3.0; looked at, not
copied): its position is only good to some 20 m, so the camera was solved from the picture (35 points of the front, focal length from the
EXIF data, error 1.7 pixels); it stands on the east side of via Gorizia, 1.6 m above the road. The sun (7 July 2012, 12:19, south-east)
lights the front, so the blocks on the other side of the street, which look west, are excluded. Photo (5) of the same series, taken from
the crossing with corso Orbassano, shows the same pillars, white bands, balconies and eaves behind the plane trees, seven storeys above
the open ground floor. Google Earth, view of 28/03/2023, looked at only (nothing copied or measured from it), shows the same block on this
outline: 12 bays, flat roof. Certain.
The sizes come from photo (7), scaled so that 12 bays fill the 46.1 m of the outline: storeys of 3.37 m, which is a little tall; if the outline
were 5% too long everything would be that much smaller.
From the photos: the seven bays next to the corner and every size in them: pillars 0.70 m wide and 18 cm proud of the wall, rough corners
(every other brick missing) on the open floor and all the way up at the street corner, white bands at each floor sunk in the brick, windows
1.6 x 1.4 m under a course of upright bricks, recessed plastered bays with balconies that narrow towards the street and light railings with
a flat bar halfway; shutters as they stood that day on the lower floors; open ground floor 3 m deep, turning round the corner, with grilles,
a dark band over them, two of the entrances, a tube lamp; from photo (5) the thin light eaves.
From Google Earth (looked at only): the order of the 12 bays (window, two balconies, two windows, ...), the pale roof with a light edge, the three
lift rooms that widen upwards and the white frames between them; the back: cream plaster, columns of windows, loggias with green awnings,
columns of solid parapets, a rain pipe, doors and small windows on the ground.
Invented details (no source shows them clearly): the front on via Filadelfia (four bays of the same kit; the view is too blurred to count them),
the south end (blind brick with white bands, like the end of the neighbour), the blind wall over the neighbour, shutters of the top floors,
the grilles of the southern half and of via Filadelfia (blank bands, no shop names), entrance 134 (at its OSM point), depth of the loggias,
flower boxes, which awnings are down. Left out: the green netting of one balcony, graffiti. The flats cannot be entered.

Frame: x along via Gorizia towards via Filadelfia (north), y into the building, z = 0 the street; pivot on the ground in the middle of
the long front. At the street corner the outline is not square (110 degrees), and the wing on via Filadelfia follows it.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402

import nt_art as nt  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

NAME = 'SM_Block_Via_Gorizia'
OUTLINE = [(-536.41, 364.87), (-532.04, 318.93), (-545.92, 312.23), (-551.89, 324.43), (-545.58, 327.40), (-548.99, 363.79)]  # way 182810420
S, N = OUTLINE[0], OUTLINE[1]
LENGTH = math.dist(S, N)
AT = ((S[0] + N[0]) / 2, (S[1] + N[1]) / 2)
ALONG = ((N[0] - S[0]) / LENGTH, (N[1] - S[1]) / LENGTH)  # the model's +X
FRONT = (-ALONG[1], ALONG[0])


def local(p):
    d = (p[0] - AT[0], p[1] - AT[1])
    return d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1])


RING = [local(p) for p in OUTLINE]  # anticlockwise from above

BRICK, PLASTER, BAND, CEILING = 'M_Brick_Turin', 'M_Cloth_Beige', 'M_Travertine', 'M_Concrete_Stadium'
RAIL, FASCIA, FRAME, GLASS = 'M_Plaster_Grey', 'M_Metal_Grey', 'M_Paint_White', 'M_Glass_Dark'
DARK, METAL, BLACK = 'M_Panel_Dark', 'M_Metal_Grey', 'M_Metal_Black'
CURTAIN, ROOF, FLOOR, POTS = 'M_Cloth_White', 'M_Concrete_Fair', 'M_Asphalt_Sidewalk', 'M_Plaster_Red'
CREAM, WHITE, AWNING, BLIND = 'M_Plaster_Cream', 'M_Plaster_White', 'M_Paint_Teal', 'M_Wall_Painted'

G = 0.05            # the floor of the arcade
Z0 = 4.83           # top of the first white band
STOREY, FLOORS = 3.37, 7
TOP = Z0 + STOREY * FLOORS
CEIL = 4.62
PIER, PROUD = 0.70, 0.18
DEEP = 3.0          # depth of the arcade
COURSE = 0.071
HEAD = 3.06         # top of grilles and entrances


class Wall:
    """An upright wall seen from outside, from its left end p to its right end q: u along it, z up, d out of it."""

    def __init__(self, p, q):
        self.o, self.len = p, math.dist(p, q)
        self.t = ((q[0] - p[0]) / self.len, (q[1] - p[1]) / self.len)
        self.n = (self.t[1], -self.t[0])
        self.turn = math.degrees(math.atan2(self.t[1], self.t[0]))

    def xy(self, u, d=0.0):
        return self.o[0] + self.t[0] * u + self.n[0] * d, self.o[1] + self.t[1] * u + self.n[1] * d

    def p(self, u, z, d=0.0):
        return (*self.xy(u, d), z)

    def face(self, a, u0, u1, z0, z1, d, mat, uvs=None, **kw):
        a.quad([self.p(u0, z0, d), self.p(u1, z0, d), self.p(u1, z1, d), self.p(u0, z1, d)], mat, uvs=uvs, **kw)

    def box(self, a, u, z, d, mat, **kw):
        size = (u[1] - u[0], d[1] - d[0], z[1] - z[0])
        a.box(size, self.p(sum(u) / 2, sum(z) / 2, sum(d) / 2), mat, rot=(0, 0, self.turn), **kw)

    def cheek(self, a, u, z0, z1, d0, d1, mat, right=True):
        """Side face at u, from depth d0 to d1, that looks to the right (or to the left)."""
        p = [self.p(u, z0, d1), self.p(u, z0, d0), self.p(u, z1, d0), self.p(u, z1, d1)]
        a.quad(p if right else p[::-1], mat)

    def flat(self, a, u0, u1, d0, d1, z, mat, up=True):
        p = [self.p(u0, z, d1), self.p(u1, z, d1), self.p(u1, z, d0), self.p(u0, z, d0)]
        a.quad(p if up else p[::-1], mat)

    def holes(self, a, u0, u1, z0, z1, d, cut, mat):
        """Plain wall with rectangular holes (u0, u1, z0, z1)."""
        zs = sorted({z0, z1, *[h[2] for h in cut], *[h[3] for h in cut]})
        for lo, hi in zip(zs, zs[1:]):
            u = u0
            for b, e in sorted((h[0], h[1]) for h in cut if h[2] < hi - 1e-6 and h[3] > lo + 1e-6) + [(u1, u1)]:
                if b - u > 1e-6:
                    self.face(a, u, b, lo, hi, d, mat)
                u = e

    def hull(self, a, u, z, d):
        a.collide_hull([self.p(i, j, k) for i in u for j in z for k in d])


def offset(ring, by):
    """The outline moved outwards by `by` (one value or one per side)."""
    n = len(ring)
    by = by if isinstance(by, (list, tuple)) else [by] * n
    sides = [Wall(ring[i], ring[(i + 1) % n]) for i in range(n)]
    out = []
    for i in range(n):
        s, w = sides[i - 1], sides[i]
        p, q = s.xy(0, by[i - 1]), w.xy(0, by[i])
        cross = s.t[0] * w.t[1] - s.t[1] * w.t[0]
        k = ((q[0] - p[0]) * w.t[1] - (q[1] - p[1]) * w.t[0]) / cross
        out.append((p[0] + s.t[0] * k, p[1] + s.t[1] * k))
    return out


EAST, NORTH, PARTY, BACK_N, BACK, SOUTH = [Wall(RING[i], RING[(i + 1) % 6]) for i in range(6)]
INNER = offset(RING, [-DEEP, -DEEP, 0, 0, 0, 0])  # the closed part of the ground floor


def bays(wall, kinds):
    """[(kind, left, right)] between the pillars of a front."""
    pitch = (wall.len - PIER) / len(kinds)
    return [(k, PIER + pitch * i, pitch * (i + 1)) for i, k in enumerate(kinds)]


EAST_BAYS = bays(EAST, 'WBBWWBBWWBBW')   # from the south; the last seven are in the photo
NORTH_BAYS = bays(NORTH, 'WBBW')
# shutters in the photo, by bay from the south and floor: how far down (0-1); 'out': pushed out at the bottom
SEEN = {11: (0, 'out', 0, 0, 1, 0.3), 10: (1, 1, 1, 0.85, 0.2), 9: (0.75, 0.35, 0.6, 0.06, 0.1), 8: (0.5, 1, 0.92, 0.45),
        7: (0.2, 0.65, 1, 0.7), 6: (0.6, 0.78, 0.9), 5: (0.3, 0.5, 0.2)}
CURTAINS = {(7, 0), (7, 1), (11, 0), (11, 2), (11, 3)}  # windows with pale curtains in the photo


# ---- pieces ----

def shutter(a, w, u0, u1, z0, z1, d, tilt=0.0):
    """Roller shutter: pale sheet, a dark line between the slats; tilt: how far its bottom is pushed out."""
    def sheet(lo, hi, out, mat, both=False):
        k0, k1 = (d + out + tilt * (z1 - v) / (z1 - z0) for v in (lo, hi))
        a.quad([w.p(u0, lo, k0), w.p(u1, lo, k0), w.p(u1, hi, k1), w.p(u0, hi, k1)], mat, both=both)
    sheet(z0, z1, 0, BLIND, bool(tilt))
    for i in range(1, int((z1 - z0) / 0.075) + 1):
        z = z1 - 0.075 * i
        if z > z0 + 0.02:
            sheet(z, z + 0.013, 0.004, METAL)
    w.box(a, (u0, u1), (z0 - 0.03, z0 + 0.01), (d + tilt - 0.015, d + tilt + 0.01), METAL)


def window(a, w, u0, u1, z0, z1, down, d=0.0, leaves=3, door=False, curtain=False, around=BRICK, fine=True):
    """Hole 14 cm deep with its frame, glass, shutter and sill."""
    s = d - 0.14
    w.cheek(a, u0, z0, z1, s, d, around, True)
    w.cheek(a, u1, z0, z1, s, d, around, False)
    w.flat(a, u0, u1, s, d, z1, around, False)
    tilt = 0.45 if down == 'out' else 0.0
    down = 0.97 if down == 'out' else down
    low = z1 - (z1 - z0) * down
    if down < 0.97 or tilt:
        w.face(a, u0, u1, z0, z1, s, CURTAIN if curtain else GLASS)
        t = 0.06
        top = min(z1, low + 0.05)
        cuts = [u0 + t / 2 + (u1 - u0 - t) * i / leaves for i in range(leaves + 1)]
        for u in cuts:
            w.box(a, (u - t / 2, u + t / 2), (z0, top), (s, s + 0.05), FRAME)
        for z in (z0 + t / 2, z0 + 0.85 if door else None, z1 - t / 2):
            if z and z < top:
                w.box(a, (u0 + t, u1 - t), (z - t / 2, z + t / 2), (s, s + 0.045), FRAME)
    if down > 0.02:
        shutter(a, w, u0, u1, low + 0.03, z1, d - 0.07, tilt)
    if not door:
        w.box(a, (u0 - 0.05, u1 + 0.05), (z0 - 0.05, z0), (s, d + 0.05), BAND)
        if fine:  # the course of upright bricks
            w.face(a, u0 - 0.06, u1 + 0.06, z1, z1 + 0.24, d + 0.004, BRICK, uvs=[(0, 0.1), (0, u1 - u0 + 0.22), (0.24, u1 - u0 + 0.22), (0.24, 0.1)])


def railing(a, points, z, step=0.125, mat=RAIL):
    """Light railing along a broken line: top and bottom rails, flat bar halfway, thin round bars."""
    for p, q in zip(points, points[1:]):
        d = math.dist(p, q)
        mid, turn = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), (0, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
        for h, tall, thick in ((1.07, 0.025, 0.045), (0.57, 0.08, 0.05), (0.07, 0.025, 0.03)):
            a.box((d + 0.02, thick, tall), (*mid, z + h), mat, rot=turn)
        n = max(1, round(d / step))
        for i in range(1, n):
            a.cyl(0.0085, 1.0, (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, z + 0.57), mat, seg=4, cap=False)
    for i, p in enumerate(points):
        a.box((0.04, 0.04, 1.07), (*p, z + 0.535), mat)


def balcony(a, w, u0, u1, z, d, rnd):
    """Slab that narrows towards the street between two pillars: grey edge in two steps, pale underside. z: its floor."""
    def ring(k):
        return [w.xy(u, e) for u, e in ((u0, d), (u0, PROUD), (u0 + 0.45 + k * 0.6, 1.46 - k), (u1 - 0.45 - k * 0.6, 1.46 - k), (u1, PROUD), (u1, d))]
    for k, lo, hi in ((0.0, z - 0.13, z), (0.06, z - 0.21, z - 0.13)):
        a.prism(ring(k), hi - lo, FASCIA, axis='z', at=(0, 0, (lo + hi) / 2))
    a.quad([(*p, z - 0.212) for p in ring(0.11)[1:5]][::-1], CEILING)
    path = [(u0 + 0.03, PROUD + 0.03), (u0 + 0.49, 1.41), (u1 - 0.49, 1.41), (u1 - 0.03, PROUD + 0.03)]
    railing(a, [w.xy(*p) for p in path], z)
    for i in range(rnd.choice((0, 0, 1, 2, 3))):  # flower boxes
        u = u0 + 0.85 + 0.62 * i
        w.box(a, (u - 0.25, u + 0.25), (z, z + 0.17), (1.12, 1.30), POTS)


def pillar(a, w, u0, full=False):
    """One pillar: on the open floor its two street edges miss every other brick; above, a plain pilaster (full: notched to the top)."""
    u1, back, t, n = u0 + PIER, -0.76, 0.125, 0.06
    w.box(a, (u0 + t, u1 - t), (0, CEIL), (back, PROUD), BRICK)
    for s in ((u0, u0 + t), (u1 - t, u1)):
        w.box(a, s, (0, CEIL), (back, PROUD - n), BRICK)
    teeth(a, w, u0, u0 + t, PROUD - n, 0, CEIL, left=True)
    teeth(a, w, u1 - t, u1, PROUD - n, 0, CEIL, left=False)
    w.box(a, (u0, u1), (CEIL, TOP), (-0.3, PROUD), BRICK)
    w.hull(a, (u0, u1), (0, CEIL), (back, PROUD))


def teeth(a, w, u0, u1, d, z0, z1, left):
    """The bricks that stand in the notched edge: front, outer end, top and bottom."""
    for i in range(int((z1 - z0) / COURSE / 2)):
        z = z0 + COURSE * 2 * i
        w.face(a, u0, u1, z, z + COURSE, PROUD, BRICK)
        w.cheek(a, u0 if left else u1, z, z + COURSE, d, PROUD, BRICK, right=not left)
        w.flat(a, u0, u1, d, PROUD, z + COURSE, BRICK)
        w.flat(a, u0, u1, d, PROUD, z, BRICK, up=False)


def corner_pillar(a):
    """The one at the street corner: it has a face on each street, and its edge is notched all the way up."""
    e, n = EAST, NORTH
    u = e.len - PIER
    c = offset(RING, PROUD)[1]
    t = 0.13
    at_e, at_n = (c[0] - e.t[0] * t, c[1] - e.t[1] * t), (c[0] + n.t[0] * t, c[1] + n.t[1] * t)
    in_ = offset(RING, PROUD - 0.06)[1]
    core = [e.xy(u, PROUD), at_e, in_, at_n, n.xy(PIER, PROUD), n.xy(PIER, -0.76), e.xy(u, -0.76)]
    a.prism(core, CEIL, BRICK, axis='z', at=(0, 0, CEIL / 2))
    up = [*core[:5], n.xy(PIER, -0.3), e.xy(u, -0.3)]
    a.prism(up, TOP - CEIL, BRICK, axis='z', at=(0, 0, (TOP + CEIL) / 2))
    for i in range(int(TOP / COURSE / 2)):
        z, h = COURSE * 2 * i, COURSE
        for p, q in ((at_e, c), (c, at_n)):
            a.quad([(*p, z), (*q, z), (*q, z + h), (*p, z + h)], BRICK)
        a.quad([(*at_e, z + h), (*c, z + h), (*at_n, z + h), (*in_, z + h)], BRICK)
        a.quad([(*in_, z), (*at_n, z), (*c, z), (*at_e, z)], BRICK)
    a.collide_hull([(*p, z) for p in (e.xy(u, PROUD), c, n.xy(PIER, PROUD), n.xy(PIER, -0.76), e.xy(u, -0.76)) for z in (0, CEIL)])


# ---- the fronts ----

def front(a, w, row, seen, rnd):
    for i, (kind, u0, u1) in enumerate(row):
        for k in range(FLOORS):
            z = Z0 + STOREY * k          # the floor of this storey, top of its band
            up = z + STOREY
            fixed = seen.get(i, ())
            down = fixed[k] if k < len(fixed) else rnd.choice([0, 0.2, 0.4, 0.6, 0.8, 1, 1])
            if kind == 'W':
                narrow = w is EAST and i == len(row) - 1  # at the corner the window stands nearer to the balconies
                c = u0 + (0.3 if narrow else 0.54)
                cut = (c, c + (1.53 if narrow else 1.62), z + 1.08, z + 2.49)
                w.holes(a, u0, u1, z, up - 0.19, 0.0, [cut], BRICK)
                window(a, w, *cut, down, curtain=(i, k) in CURTAINS if k < len(fixed) else rnd.random() < 0.45)
                # the white band, sunk 4 cm in the brick
                w.face(a, u0, u1, z - 0.19, z, -0.04, BAND)
                w.flat(a, u0, u1, -0.04, 0, z, BRICK, up=False)
                if k:
                    w.flat(a, u0, u1, -0.04, 0, z - 0.19, BRICK)
                else:
                    w.flat(a, u0, u1, -0.5, -0.04, z - 0.19, BAND, up=False)
            else:
                d, m = -0.16, (u0 + u1) / 2
                cut = (m - 0.82, m + 0.82, z + 0.04, z + 2.55)
                w.holes(a, u0, u1, z - 0.2, up - 0.2, d, [cut], PLASTER)
                window(a, w, *cut, down, d=d, door=True, curtain=rnd.random() < 0.2, around=PLASTER)
                balcony(a, w, u0, u1, z + 0.02, d, rnd)
        if kind == 'W':
            w.face(a, u0, u1, TOP - 0.19, TOP, 0, BRICK)
        else:
            w.face(a, u0, u1, TOP - 0.2, TOP, -0.16, PLASTER)
        if i:
            pillar(a, w, u0 - PIER)


# columns of the back from north to south: window, loggia, solid parapet of the stairs; widths in metres
COLUMNS = (('S', 2.3), ('L', 3.4), ('W', 3.3), ('L', 3.5), ('S', 2.7), ('L', 3.3), ('W', 3.1), ('W', 3.2), ('L', 3.3), ('S', 2.5), ('L', 3.0), ('E', 2.95))
HOLLOW = 1.25  # depth of the loggias


def back(a, rnd):
    w = BACK
    k_ = w.len / sum(c[1] for c in COLUMNS)
    u = 0.0
    for kind, wide in COLUMNS:
        u0, u1 = u, u + wide * k_
        u, m = u1, (u0 + u1) / 2
        for k in range(FLOORS):
            z = Z0 + STOREY * k
            up = z + STOREY
            if kind in 'WE':
                wall = BRICK if kind == 'E' else CREAM  # the brick of the south end turns the corner
                cut = (m - 0.55, m + 0.55, z + 1.05, z + 2.45)
                w.holes(a, u0, u1, z, up, 0, [cut], wall)
                window(a, w, *cut, rnd.choice([0, 0, 0.3, 0.6, 1]), leaves=2, around=wall, fine=False)
            elif kind == 'S':  # tall solid parapet, dark opening over it
                cut = (u0 + 0.12, u1 - 0.12, z + 2.1, up - 0.15)
                w.holes(a, u0, u1, z, up, 0, [cut], CREAM)
                w.face(a, *cut, -0.45, DARK)
                w.flat(a, cut[0], cut[1], -0.45, 0, cut[2], CREAM)
                w.flat(a, cut[0], cut[1], -0.45, 0, cut[3], CREAM, up=False)
                for e, r in ((cut[0], True), (cut[1], False)):
                    w.cheek(a, e, cut[2], cut[3], -0.45, 0, CREAM, r)
            else:
                d = -HOLLOW
                cuts = [(m - 1.35, m - 0.15, z + 0.04, z + 2.45), (m + 0.35, m + 1.25, z + 1.05, z + 2.45)]
                w.holes(a, u0, u1, z, up - 0.18, d, cuts, CREAM)
                for c, door in zip(cuts, (True, False)):
                    window(a, w, *c, rnd.choice([0, 0.2, 0.5, 1]), d=d, leaves=2, door=door, around=CREAM, fine=False)
                for e, r in ((u0, True), (u1, False)):
                    w.cheek(a, e, z, up - 0.18, d, 0, CREAM, r)
                w.flat(a, u0, u1, d, 0, z + 0.01, FLOOR)
                w.flat(a, u0, u1, d, 0, up - 0.18, CREAM, up=False)
                w.face(a, u0, u1, up - 0.18, up, 0, CREAM)
                railing(a, [w.xy(u0 + 0.03, -0.05), w.xy(u1 - 0.03, -0.05)], z + 0.01, step=0.16, mat=METAL)
                state = rnd.random()
                if state < 0.4:  # awning: slanting out, or hanging down to the railing
                    out, low = (1.0, 1.75) if state < 0.27 else (0.06, 1.0)
                    a.quad([w.p(u0 + 0.1, z + low, out), w.p(u1 - 0.1, z + low, out), w.p(u1 - 0.1, up - 0.22, 0.04), w.p(u0 + 0.1, up - 0.22, 0.04)], AWNING, both=True)
            w.box(a, (u0, u1), (z - 0.1, z), (-0.02, 0.025), WHITE)
    pipe = k_ * sum(c[1] for c in COLUMNS[:7])
    a.cyl(0.055, TOP - 0.2, w.p(pipe, TOP / 2, 0.07), METAL, seg=6, cap=False)


def plain(a, w, row, rnd, mat=CREAM, band=WHITE):
    """The sides seen worst: flat wall, pale bands, windows at the distances of `row`."""
    cuts = []
    for k in range(FLOORS):
        z = Z0 + STOREY * k
        for m in row:
            cuts.append((m - 0.55, m + 0.55, z + 1.05, z + 2.45))
            window(a, w, *cuts[-1], rnd.choice([0, 0.25, 0.5, 1]), leaves=2, around=mat, fine=False)
        w.box(a, (0, w.len), (z - 0.19, z), (-0.05, 0.02), band)
    w.holes(a, 0, w.len, Z0, TOP, 0, cuts, mat)


# ---- ground floor ----

def shop(a, w, u0, u1):
    """Dark glass behind a folding grille."""
    w.face(a, u0, u1, G, HEAD, -0.25, GLASS)
    for u, r in ((u0, True), (u1, False)):
        w.cheek(a, u, G, HEAD, -0.25, 0, BRICK, r)
    w.flat(a, u0, u1, -0.25, 0, HEAD, DARK, up=False)
    w.flat(a, u0, u1, -0.25, 0, G + 0.002, FLOOR)
    n = round((u1 - u0) / 0.14)
    for i in range(n + 1):
        u = u0 + 0.02 + (u1 - u0 - 0.04) * i / n
        a.cyl(0.011, 2.95, w.p(u, G + 1.5, -0.06), BLACK, seg=4, cap=False)
    for z in (G + 0.1, G + 0.95, G + 1.95, 2.98):
        w.box(a, (u0, u1), (z - 0.02, z + 0.02), (-0.075, -0.045), BLACK)


def entrance(a, w, u0, u1):
    """Double door of grey metal with upright bars, a light over it, the bell panel (blank) on its right."""
    w.face(a, u0, u1, G, HEAD, -0.12, GLASS)
    for u, r in ((u0, True), (u1, False)):
        w.cheek(a, u, G, HEAD, -0.12, 0, BRICK, r)
    w.flat(a, u0, u1, -0.12, 0, HEAD, DARK, up=False)
    m = (u0 + u1) / 2
    for u in (u0 + 0.03, m, u1 - 0.03):
        w.box(a, (u - 0.04, u + 0.04), (G, 2.25 if u == m else HEAD), (-0.12, -0.04), METAL)
    for z, h in ((G + 0.2, 0.2), (2.2, 0.05), (3.02, 0.03)):
        w.box(a, (u0, u1), (z - h, z + h), (-0.12, -0.05), METAL)
    for i in range(1, 12):
        if i != 6:
            a.cyl(0.011, 1.75, w.p(u0 + (u1 - u0) * i / 12, 1.3, -0.07), RAIL, seg=4, cap=False)
    w.box(a, (u1 + 0.25, u1 + 0.5), (1.15, 1.6), (0, 0.03), METAL)
    w.box(a, (u1 + 0.28, u1 + 0.47), (1.19, 1.56), (0.03, 0.035), BAND)


def arcade(a):
    """Floor, ceiling, back wall with grilles and entrances, lamps."""
    east, north = Wall(INNER[0], INNER[1]), Wall(INNER[1], INNER[2])
    x = EAST.len  # measured from the street corner; the last three grilles and the last two doors are in the photo
    doors = [(x - 39.2, x - 37.7), (x - 20.9, x - 19.4), (x - 7.0, x - 5.5)]
    grilles = [(x - k - 3.4, x - k) for k in (10.0, 13.9, 25.0, 28.7, 32.4, 42.0)]
    span = (north.len - 1.6) / 4
    for w, row, entries, shops in ((east, EAST_BAYS, doors, grilles), (north, NORTH_BAYS, [], [(1 + span * i, 0.6 + span * (i + 1)) for i in range(4)])):
        for c in entries:
            entrance(a, w, *c)
        for c in shops:
            shop(a, w, *c)
        for kind, u0, u1 in row:
            if kind == 'B' and u1 < w.len:  # tube lamp on the ceiling
                m = (u0 + u1) / 2
                w.box(a, (m - 0.65, m + 0.65), (CEIL - 0.24, CEIL - 0.17), (1.45, 1.57), 'M_Light_White')
                for u in (m - 0.5, m + 0.5):
                    w.box(a, (u - 0.01, u + 0.01), (CEIL - 0.17, CEIL), (1.5, 1.52), BLACK)
        w.holes(a, 0, w.len, G, HEAD, 0, [(*c, G, HEAD) for c in entries + shops], BRICK)
        w.box(a, (0.01, w.len - 0.01), (HEAD, 3.72), (-0.05, 0.06), DARK)
        w.face(a, 0, w.len, 3.72, CEIL, 0, CEILING)
    # ceiling and floor between outline and back wall; the wall of the neighbour closes the north end
    for z, mat, up in ((CEIL, CEILING, False), (G, FLOOR, True)):
        edge = offset(RING, [PROUD if up else -0.02, PROUD if up else -0.02, 0, 0, 0, 0])
        for i in (0, 1):
            q = [(*p, z) for p in (edge[i], edge[i + 1], INNER[i + 1], INNER[i])]
            a.quad(q if up else q[::-1], mat)
    edge = offset(RING, [PROUD, PROUD, 0, 0, 0, 0])
    for p, q in ((edge[0], edge[1]), (edge[1], edge[2])):  # the kerb of that floor
        a.quad([(*p, 0), (*q, 0), (*q, G), (*p, G)], FASCIA)
    end = Wall(NORTH.xy(NORTH.len), INNER[2])
    end.box(a, (-PROUD, end.len), (0, CEIL), (-0.25, 0), BRICK)
    end.hull(a, (-PROUD, end.len), (0, CEIL), (-0.25, 0))


def ground_back(a):
    """The closed sides of the ground floor: doors and small windows towards the courtyard; the arcade stays open at the south end."""
    for w, doors, row, mat in ((BACK_N, (), (3.5,), CREAM), (BACK, (1.2, 5.6, 17.6, 30.2, 34.8), (3.4, 8.0, 12.0, 20.0, 24.5, 32.2), CREAM), (SOUTH, (), (), BRICK)):
        u1 = w.len - (DEEP if w is SOUTH else 0)
        cuts = [(u - 0.6, u + 0.6, 1.6, 2.5) for u in row]
        for c in cuts:
            window(a, w, *c, 0, leaves=2, around=mat, fine=False)
        for u in doors:
            cuts.append((u - 0.55, u + 0.55, 0, 2.4))
            w.face(a, *cuts[-1], -0.15, DARK)
            w.flat(a, u - 0.55, u + 0.55, -0.15, 0, 2.4, mat, up=False)
            for e, r in ((u - 0.55, True), (u + 0.55, False)):
                w.cheek(a, e, 0, 2.4, -0.15, 0, mat, r)
        if w is BACK:  # brick under the brick column of the south end
            k = w.len * (1 - COLUMNS[-1][1] / sum(c[1] for c in COLUMNS))
            w.holes(a, 0, k, 0, Z0, 0, [c for c in cuts if c[1] < k], mat)
            w.holes(a, k, u1, 0, Z0, 0, [c for c in cuts if c[0] > k], BRICK)
        else:
            w.holes(a, 0, u1, 0, Z0 - 0.19, 0, cuts, mat)
    SOUTH.face(a, SOUTH.len - DEEP, SOUTH.len, CEIL, Z0, 0, BRICK)


def roof(a):
    """Pale flat roof, light edge with a low upstand, three lift rooms wider at the top, white frames between them."""
    wide = [0.62, 0.62, 0.0, 0.3, 0.3, 0.3]
    edge = offset(RING, wide)
    a.prism(edge, 0.2, BAND, axis='z', at=(0, 0, TOP + 0.1))
    inner = offset(RING, [k - 0.55 for k in wide])
    b = nt.bmesh.new()
    b.faces.new([b.verts.new((*p, TOP + 0.24)) for p in inner])
    nt.bmesh.ops.triangulate(b, faces=b.faces)
    a._add(b, ROOF, None, smooth=False)
    for i in range(6):
        p, q, r, s = edge[i], edge[(i + 1) % 6], inner[(i + 1) % 6], inner[i]
        a.quad([(*p, TOP + 0.2), (*q, TOP + 0.2), (*q, TOP + 0.5), (*p, TOP + 0.5)], BAND)
        a.quad([(*r, TOP + 0.2), (*s, TOP + 0.2), (*s, TOP + 0.5), (*r, TOP + 0.5)], BAND)
        a.quad([(*p, TOP + 0.5), (*q, TOP + 0.5), (*r, TOP + 0.5), (*s, TOP + 0.5)], BAND)
    z, rooms = TOP + 0.2, (-17.0, 0.0, 13.5)
    for x in rooms:
        a.prism([(x - 1.7, z), (x + 1.7, z), (x + 2.5, z + 2.5), (x - 2.5, z + 2.5)], 3.6, WHITE, axis='y', at=(0, 5.4, 0))
        a.box((5.4, 4.0, 0.16), (x, 5.4, z + 2.58), BAND)
        a.box((0.9, 0.06, 0.6), (x, 3.58, z + 1.5), DARK)
    for p, q in zip(rooms, rooms[1:]):  # the frames: posts and beams
        for y in (5.6, 8.0):
            a.box((q - p - 5.0, 0.2, 0.3), ((p + q) / 2, y, z + 2.2), WHITE)
            for i in range(1, 4):
                a.box((0.22, 0.22, 2.1), (p + 2.5 + (q - p - 5.0) * i / 4, y, z + 1.05), WHITE)


def block():
    a = Asset(NAME, 'Landmarks', 90000)
    rnd = random.Random(130)
    parts = {
        'east front': lambda: front(a, EAST, EAST_BAYS, SEEN, rnd),
        'north front': lambda: front(a, NORTH, NORTH_BAYS, {}, rnd),
        'end pillars': lambda: (pillar(a, EAST, 0), corner_pillar(a), pillar(a, NORTH, NORTH.len - PIER)),
        'arcade': lambda: arcade(a),
        'back': lambda: (back(a, rnd), plain(a, BACK_N, (2.0, 4.8), rnd), plain(a, SOUTH, (), rnd, BRICK, BAND), PARTY.face(a, 0, PARTY.len, 0, TOP, 0, BRICK),
                         ground_back(a)),
        'roof': lambda: roof(a),
    }
    for name, part in parts.items():
        before = sum(len(f.verts) - 2 for f in a.bm.faces)
        part()
        print('   {:12s} {:6d} tris'.format(name, sum(len(f.verts) - 2 for f in a.bm.faces) - before))
    brick = a.slot(BRICK)
    for f in a.bm.faces:  # the bricks of the photo are longer and thinner than those of the texture (courses of 7.1 cm instead of 7.9)
        if f.material_index == brick:
            for loop in f.loops:
                loop[a.uv].uv = (loop[a.uv].uv[0] * 0.8, loop[a.uv].uv[1] * 1.11)
    # collision: the closed ground floor, the storeys above, the floor of the arcade
    i, r = INNER, RING
    for ring, z in (((i[0], i[1], r[4], r[5]), (0, CEIL)), ((i[1], i[2], r[3], r[4]), (0, CEIL)),
                    ((r[0], r[1], r[4], r[5]), (CEIL, TOP + 0.2)), ((r[1], r[2], r[3], r[4]), (CEIL, TOP + 0.2)),
                    ((r[0], r[1], i[1], i[0]), (-0.1, G)), ((r[1], r[2], i[2], i[1]), (-0.1, G))):
        a.collide_hull([(*p, h) for p in ring for h in z])
    return a


def check_arcade(a):
    """People can walk under the building, on both streets, and come in between the pillars."""
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for k, o in enumerate(a._objects(False)):
        me, n = o.data, len(verts)
        if k:
            verts += [v.co.copy() for v in me.vertices]
            faces += [[n + j for j in f.vertices] for f in me.polygons]
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    tree = BVHTree.FromPolygons(verts, faces)
    mid = offset(RING, [-1.85, -1.85, 0, 0, 0, 0])
    walk = [Wall(SOUTH.xy(SOUTH.len - 1.85, 1.5), mid[1]), Wall(mid[1], NORTH.xy(NORTH.len - 0.8, -1.85))]
    for w, row in ((EAST, EAST_BAYS), (NORTH, NORTH_BAYS)):
        walk += [Wall(w.xy((u0 + u1) / 2, 2.0), w.xy((u0 + u1) / 2, -1.9)) for _k, u0, u1 in row[:-1]]
    for w in walk:
        for j in range(int(w.len / 0.1)):
            p = Vector(w.p(j * 0.1, 0))
            down = tree.ray_cast(p + Vector((0, 0, 1)), Vector((0, 0, -1)), 1.2)[0]
            assert down is None or down.z < 0.1, 'step at {}'.format(tuple(p))
            for h in (0.3, 1.0, 1.8):
                for side in (w.n, (-w.n[0], -w.n[1])):
                    hit = tree.ray_cast(p + Vector((0, 0, h)), Vector((*side, 0)), 0.45)
                    assert hit[0] is None, 'no room at {}'.format(tuple(p))
    print('   the arcade is open on both streets')


VIEWS = {  # target, eye, lens
    'Photo': (None, (-10.2, -23.0, 1.6), 31.95),   # the solved camera of photo (7)
    'Corner': ((17, 5, 13.5), (49, -26, 1.7), 24),
    'Back': ((2, 10, 13), (-26, 62, 30), 32),
    'Arcade': ((10, 1.2, 2.2), (-12, -1.0, 1.7), 24),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    draft = 'draft' in args
    views = [v for v in VIEWS if v in args] or ([] if 'none' in args else ['Photo', 'Corner'])
    nt.reset()
    a = block()
    print('   total {} tris'.format(sum(len(f.verts) - 2 for f in a.bm.faces)))
    check_arcade(a)
    if not draft:
        a.export()  # before place(): the mesh in the file must have the contract's name
    a.place()
    if not draft:
        nt.save('Block_Via_Gorizia')
        nt.write_qa('Block_Via_Gorizia', [a])
    inside = OUTLINE[5]
    mid = [round((AT[k] * 2 + inside[k]) / 3, 2) for k in (0, 1)]
    print('placement: "at": [{:.2f}, {:.2f}], "front": [{:.4f}, {:.4f}], "replaces": {}'.format(*AT, *FRONT, mid))
    nt.studio((0, 0, 10), (0, -40, 2), 30, sun=(27.4, 0, -43.9))  # the sun of 7 July, 12:19
    for name in views:
        target, eye, lens = VIEWS[name]
        nt.camera(target or (0, 0, 0), eye, lens)
        if target is None:  # 53.2 degrees from the front's normal towards the corner, 5.7 up, 0.6 of roll
            cam = bpy.context.scene.camera
            yaw, pitch = math.radians(53.2), math.radians(5.7)
            look = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
            cam.rotation_euler = (look.to_track_quat('-Z', 'Y') @ nt.Matrix.Rotation(math.radians(-0.6), 3, 'Z').to_quaternion()).to_euler()
        w = 800 if draft else 1280
        size = (w, w * 3 // 4) if target is None else (w, w * 5 // 8)
        folder = Path(args[args.index('draft') + 1]) if draft else nt.ART / 'renders'
        nt.render(folder / 'Block_Via_Gorizia_{}.jpg'.format(name), size, 12 if draft else 24)


if __name__ == '__main__':
    main()
