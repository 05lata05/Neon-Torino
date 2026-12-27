"""Red arch and footbridge of the 2006 Winter Olympics, from the former wholesale market to the Lingotto (A8), to walk across. From the root:
    blender --background --python art/tools/build_arco_olimpico.py      (-- View [View]: only those pictures; -- none: only the files)

Real data (art/refs/Passerella_Olimpica/STUDY.md): axis of the deck, feet of the arch 55 m apart, covered walkway and stairs from OpenStreetMap
(ways 1444718045, 1444718044, 26292787, 1384766471, 14598205xx); arch 69 m high, triangular in section, leaning towards the Lingotto, 32 stays,
longest 113 m; clear span 156 m over the railway, deck 11.8 m above the ground at most, 368 m long (Wikipedia, ferrovie.it); the lean (28 m at the
top), heights of the deck, legs and where the stays end from the designers' elevation, looked at and never copied; good to about 1 m.
Invented: section of the deck (3.6 m of way between slanted steel parapets), size of the arch's section (3 m), shape of the legs, spiral stair round
the lift at the market end (there the map has a curved stair), stair at the car park, inside of the covered walkway, lamps. The lift is closed.

Frame: x east, y north, z = 0 the street; pivot between the feet of the arch.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nt_art import Vector  # noqa: E402
import nt_art as nt  # noqa: E402
from pool_parts import CONC, DARK, DECK, PLASTER, STEEL, Place, place, run  # noqa: E402

NAME = 'SM_Arco_Olimpico'
FRAME = (921.7, 1609.5), (0.0, 1.0)
RED, SILVER, LAMP = 'M_Paint_Red', 'M_Paint_Silver', 'M_Light_White'
FEET = (911.5, 1635.5), (932.0, 1583.5)
HIGH, LEAN = 69.0, 28.0
AXIS = [(862.8, 1585.4), (893, 1601.6), (921.6, 1614.7), (957.5, 1629), (1008.6, 1645.2), (1065.3, 1659), (1138.6, 1671.2), (1211.1, 1682.6)]
LEVELS = [(0, 9.4), (60, 10.9), (150, 11.8), (240, 11.0), (370, 8.6)]
HALF = 1.8                                    # half of the way
OLD, NEW = 8.6, 5.74                          # covered walkway: at the footbridge, at the Lingotto's first floor


CLEAR = [((e - FRAME[0][0], FRAME[0][1] - s), 5.0) for e, s in FEET]  # no parked cars or trees here: (x, y), radius


def world(x, y):
    return FRAME[0][0] + x, FRAME[0][1] - y


def loc(e, s):
    return e - FRAME[0][0], FRAME[0][1] - s


def line():
    """The axis every 4 m through the points of the map, rounded (Catmull-Rom): [(x, y, z, distance)]."""
    p = [loc(*q) for q in AXIS]
    p = [tuple(2 * a - b for a, b in zip(p[0], p[1])), *p, tuple(2 * a - b for a, b in zip(p[-1], p[-2]))]
    fine = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(40):
            t = k / 40
            fine.append(tuple(0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t
                                     + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    fine.append(p[-2])
    out, run_, last = [], 0.0, None
    for q in fine:
        run_ += math.dist(q, last) if last else 0.0
        last = q
        if not out or run_ - out[-1][3] >= 4.0:
            out.append((*q, height(run_), run_))
    out.append((*fine[-1], height(run_), run_))
    return out


def height(s):
    for (a, za), (b, zb) in zip(LEVELS, LEVELS[1:]):
        if s <= b:
            t = (s - a) / (b - a)
            return za + (zb - za) * t
    return LEVELS[-1][1]


def sides(pts):
    """Unit vectors to the left of a line at every point."""
    out = []
    for i in range(len(pts)):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        out.append((-(b[1] - a[1]) / d, (b[0] - a[0]) / d))
    return out


def ribbon(a, pts, profile, mat):
    """Sweeps a section [(left, up)] along a line."""
    left = sides(pts)
    a.loft([[(p[0] + n[0] * u, p[1] + n[1] * u, p[2] + v) for u, v in profile] for p, n in zip(pts, left)], mat)


def hulls(a, pts, u0, u1, v0, v1):
    left = sides(pts)
    for (p, n), (q, m) in zip(zip(pts, left), zip(pts[1:], left[1:])):
        a.collide_hull([(r[0] + k[0] * u, r[1] + k[1] * u, r[2] + v) for r, k in ((p, n), (q, m)) for u in (u0, u1) for v in (v0, v1)])


def deck(a, pts):
    h = HALF
    ribbon(a, pts, [(h + 0.1, 0), (-h - 0.1, 0), (-h - 0.1, -0.12), (h + 0.1, -0.12)], DECK)
    ribbon(a, pts, [(-2.6, -0.12), (2.6, -0.12), (1.0, -1.0), (-1.0, -1.0)], STEEL)
    for s in (-1, 1):
        ribbon(a, pts, [(s * h, 0), (s * (h + 0.75), 1.25), (s * (h + 0.83), 1.2), (s * (h + 0.83), -0.12), (s * h, -0.12)], SILVER)
        ribbon(a, pts, [(s * (h + 0.60), 1.32), (s * (h + 0.68), 1.32), (s * (h + 0.68), 1.4), (s * (h + 0.60), 1.4)], STEEL)
        hulls(a, pts, s * (h + 0.35), s * (h + 0.8), -0.2, 1.5)
    hulls(a, pts, -h - 0.4, h + 0.4, -0.4, 0)


def arch_point(u):
    """u from -1 (south foot) to 1 (north foot)."""
    f, g = loc(*FEET[0]), loc(*FEET[1])
    mid, half = ((f[0] + g[0]) / 2, (f[1] + g[1]) / 2), ((g[0] - f[0]) / 2, (g[1] - f[1]) / 2)
    d = math.hypot(*half)
    out = (half[1] / d, -half[0] / d)
    out = out if out[0] > 0 else (-out[0], -out[1])
    k = 1 - abs(u) ** 2.35
    return Vector((mid[0] + half[0] * u + out[0] * LEAN * k, mid[1] + half[1] * u + out[1] * LEAN * k, HIGH * k))


def arch(a):
    n, rows = 72, []
    us = [math.copysign(abs(t) ** 0.8, t) for t in (-1 + 2 * k / n for k in range(n + 1))]
    c = arch_point(0)
    plane = (arch_point(1) - arch_point(-1)).cross(c - arch_point(-1)).normalized()
    for i, u in enumerate(us):
        p = arch_point(u)
        t = (arch_point(us[min(n, i + 1)]) - arch_point(us[max(0, i - 1)])).normalized()
        o = t.cross(plane).normalized()
        o = o if o.dot(p - Vector((c.x, c.y, 20))) > 0 else -o
        rows.append([tuple(p + o * 0.8 + plane * 1.55), tuple(p + o * 0.8 - plane * 1.55), tuple(p - o * 1.7)])
    a.loft(rows, RED)
    for u in (-1, 1):
        p = arch_point(u)
        a.block(p.x - 2.6, p.x + 2.6, p.y - 2.6, p.y + 2.6, -0.3, 0.7, CONC)
        q = arch_point(u * 0.985)
        a.collide((3.2, 3.2, 6), ((p.x + q.x) / 2, (p.y + q.y) / 2, 3))


def at(pts, s):
    for p, q in zip(pts, pts[1:]):
        if s <= q[3]:
            t = (s - p[3]) / (q[3] - p[3])
            return Vector([p[i] + (q[i] - p[i]) * t for i in range(3)])
    return Vector(pts[-1][:3])


def stays(a, pts):
    left = sides(pts)
    back, front = [3, 20, 37, 51, 62], [90 + 11.9 * k for k in range(11)]
    for way in (back, front):
        far = way if way is back else way[::-1]
        for k, s in enumerate(far):
            u = 0.07 + (0.80 - 0.07) * k / (len(far) - 1)
            i = min(range(len(pts)), key=lambda j: abs(pts[j][3] - s))
            for d in (-1, 1):
                foot = at(pts, s) + Vector((left[i][0], left[i][1], 0)) * d * (HALF + 0.75)
                foot.z += 0.9
                top = min((arch_point(u), arch_point(-u)), key=lambda v: (v - foot - Vector((left[i][0], left[i][1], 0)) * d * 40).length)
                a.tube([tuple(foot), tuple(top)], 0.055, STEEL, seg=5)


def legs(a, pts):
    left = sides(pts)
    for s, wide in ((8, 0), (36, 0), (54, 1), (70, 1), (84, 1), (243, 1), (266, 0), (288, 1), (310, 0), (330, 0), (350, 0)):
        p = at(pts, s)
        i = min(range(len(pts)), key=lambda j: abs(pts[j][3] - s))
        n = left[i]
        for d in (-1, 1):
            foot = (p.x + n[0] * d * 0.5 + n[1] * 2.4 * d * wide, p.y + n[1] * d * 0.5 - n[0] * 2.4 * d * wide, 0.5)
            a.tube([foot, (p.x + n[0] * d * 1.3, p.y + n[1] * d * 1.3, p.z - 0.55)], 0.17, STEEL, seg=8)
        a.block(p.x - 1.3 - wide, p.x + 1.3 + wide, p.y - 1.3, p.y + 1.3, -0.2, 0.5, CONC)
        a.collide((0.9, 0.9, p.z - 0.6), (p.x, p.y, (p.z - 0.6) / 2))
        CLEAR.append(((p.x, p.y), 4.5))


def spiral(a, pts):
    """Two turns round the lift, from the square of the market up to the deck."""
    end, nxt = Vector(pts[0][:3]), Vector(pts[1][:3])
    d = (end - nxt)
    d.z = 0
    d.normalize()
    r0, r1, top, n = 1.45, 3.25, end.z, 56
    c = Vector((end.x, end.y, 0)) + d * (r1 + 0.9)
    CLEAR.append(((c.x, c.y), 6.0))
    a0 = math.atan2(-d.y, -d.x)               # where the deck comes in
    spread = 2 * math.pi / 28

    def pt(r, k, z):
        t = a0 - spread * k
        return c.x + r * math.cos(t), c.y + r * math.sin(t), z
    rise = top / n
    for k in range(n):                        # k steps below the deck
        z = top - rise * (k + 1)
        ring = [pt(r0, k + 0.5, 0), pt(r1, k + 0.5, 0), pt(r1, k + 1.5, 0), pt(r0, k + 1.5, 0)]
        lo, hi = max(z - 0.16, -0.05), z
        for f in ([(x, y, hi) for x, y, _ in ring], [(x, y, lo) for x, y, _ in ring][::-1], [(*ring[0][:2], lo), (*ring[1][:2], lo), (*ring[1][:2], hi), (*ring[0][:2], hi)],
                  [(*ring[2][:2], lo), (*ring[3][:2], lo), (*ring[3][:2], hi), (*ring[2][:2], hi)]):
            a.quad(f, DECK, both=True)
    ups = [(k + 0.5, top - rise * (k + 0.5)) for k in range(0, n + 1, 2)]
    ups[0], ups[-1] = (0.5, top), (n + 0.5, 0.02)
    for (k, z), (j, w) in zip(ups, ups[1:]):
        p0, p1, q0, q1 = pt(r0, k, z), pt(r1, k, z), pt(r0, j, w), pt(r1, j, w)
        for tri in ((p0, p1, q0), (p1, q1, q0)):
            a.collide_hull([v for v in tri] + [(x, y, zz - 0.2) for x, y, zz in tri])
        a.collide_hull([(x, y, zz + dz) for x, y, zz in (pt(r1, k, z), pt(r1 + 0.12, k, z), pt(r1, j, w), pt(r1 + 0.12, j, w)) for dz in (-0.2, 1.1)])
    for r in (r1 + 0.02,):
        rows = [[pt(r, k, z - 0.2), pt(r, k, z + 1.05), pt(r + 0.05, k, z + 1.05), pt(r + 0.05, k, z - 0.2)] for k, z in ups]
        a.loft(rows, SILVER)
    a.cyl(r0 - 0.1, top + 3.0, (c.x, c.y, (top + 3.0) / 2), DARK, seg=20)
    a.cyl(r0 + 0.05, 0.3, (c.x, c.y, top + 3.1), STEEL, seg=20)
    for z in (2.6, 5, 7.4, top):
        a.cyl(r0 - 0.04, 0.12, (c.x, c.y, z), STEEL, seg=20)
    a.collide_hull([(c.x + (r0 - 0.1) * math.cos(t), c.y + (r0 - 0.1) * math.sin(t), z) for t in [k * math.pi / 6 for k in range(12)] for z in (0, top + 3)])
    # landing from the deck to the first step, and its railing round the shaft
    out = r1 + 0.05
    near = [pt(out, k, top) for k in (0.5, 0, -1, -2, -3)]
    inner = [pt(r0, k, top) for k in (-3, -2, -1, 0, 0.5)]
    n_ = Vector((-d.y, d.x, 0))
    e1, e2 = end + n_ * (HALF + 0.1), end - n_ * (HALF + 0.1)
    e1, e2 = (e1, e2) if (e1 - Vector(near[-1])).length < (e2 - Vector(near[-1])).length else (e2, e1)
    for hull in (near + inner, [tuple(e1), tuple(e2), near[0], near[1], near[-1]]):
        xs = [Vector(v) for v in hull]
        m = sum(xs, Vector()) / len(xs)
        xs.sort(key=lambda v: math.atan2(v.y - m.y, v.x - m.x))
        a.face([tuple(v) for v in xs], DECK)
        a.face([(v.x, v.y, v.z - 0.2) for v in xs], STEEL, (0, 0, -1))
        a.collide_hull([(v.x, v.y, v.z + dz) for v in xs for dz in (0, -0.3)])
    for p, q in ((e1, Vector(near[-1])), (e2, Vector(near[0])), (Vector(near[-1]), Vector(inner[0]))):
        fence(a, tuple(p), tuple(q))
    return pt


def fence(a, p, q, high=1.1):
    v = Vector(q) - Vector(p)
    if v.length < 0.15:
        return
    n = Vector((-v.y, v.x, 0)).normalized() * 0.03
    corners = [Vector(p) + n, Vector(q) + n, Vector(q) - n, Vector(p) - n]
    up = Vector((0, 0, high))
    for i in range(4):
        b, c = corners[i], corners[(i + 1) % 4]
        a.quad([tuple(b), tuple(c), tuple(c + up), tuple(b + up)], SILVER, both=True)
    a.quad([tuple(c + up) for c in corners], STEEL, both=True)
    a.collide_hull([tuple(c + k) for c in corners for k in (Vector(), up)])


def strip(a, p, q, half, mat=DECK, thick=0.25, rails=True):
    """A straight piece of floor, level or sloping, between two points."""
    p, q = Vector(p), Vector(q)
    v = q - p
    n = Vector((-v.y, v.x, 0)).normalized() * half
    ring = [p + n, p - n, q - n, q + n]
    low = Vector((0, 0, -thick))
    a.face([tuple(c) for c in ring], mat)
    a.face([tuple(c + low) for c in ring], STEEL, (0, 0, -1))
    for i in range(4):
        b, c = ring[i], ring[(i + 1) % 4]
        a.quad([tuple(b + low), tuple(c + low), tuple(c), tuple(b)], STEEL, both=True)
    a.collide_hull([tuple(c + k) for c in ring for k in (Vector(), low)])
    if rails:
        fence(a, tuple(p + n), tuple(q + n))
        fence(a, tuple(p - n), tuple(q - n))


def steps(a, p, q, half):
    """Stairs from p down to q."""
    p, q = Vector(p), Vector(q)
    n = max(1, round((p.z - q.z) / 0.168))
    flat = Vector((q.x - p.x, q.y - p.y, 0)) / n
    side = Vector((-flat.y, flat.x, 0)).normalized() * half
    for k in range(n):
        b = p + flat * k
        z = p.z - (p.z - q.z) * (k + 1) / n
        ring = [b + side, b - side, b + flat - side, b + flat + side]
        a.quad([(v.x, v.y, z) for v in ring], DECK, both=True)
        a.quad([(ring[0].x, ring[0].y, z), (ring[1].x, ring[1].y, z), (ring[1].x, ring[1].y, z + 0.17), (ring[0].x, ring[0].y, z + 0.17)], STEEL, both=True)
    a.collide_hull([tuple(v + s + k) for v in (p, q) for s in (side, -side) for k in (Vector(), Vector((0, 0, -0.35)))])
    for s in (side, -side):
        fence(a, tuple(p + s), tuple(q + s))


def car_park(a):
    """Corner over the car park: to the covered walkway, and a stair down."""
    z = OLD
    a0, a1, a2 = (Vector((*loc(*p), z)) for p in ((1211.1, 1682.6), (1213.1, 1676.8), (1216.4, 1668.1)))
    e = Vector((loc(1333.9, 1713.3)[0] - a2.x, loc(1333.9, 1713.3)[1] - a2.y, 0)).normalized()
    v = (a2 - a0).normalized()
    side = Vector((-v.y, v.x, 0))
    side = side if side.dot(e) > 0 else -side
    end = a2 + v * 2.0
    start = a0 - v * 2.0
    strip(a, start, end, 1.9, rails=False)
    # railings with gaps: the deck comes from the west, the walkway and the stair leave to the east
    w = 1.9
    west, east = -side * w, side * w
    fence(a, start + west, start + east)
    fence(a, end + west, end + east)
    fence(a, a0 + v * 2.6 + west, end + west)
    gap0, gap1 = 4.2, 6.4                    # the stair, metres from the corner
    far = (a2 - a0).length
    fence(a, start + east, a0 + v * gap0 + east)
    fence(a, a0 + v * gap1 + east, a0 + v * (far - 1.9) + east)
    top = a0 + v * (gap0 + gap1) / 2 + east
    down = -v                                 # the stair turns back along the walkway
    q = top + side * 7.4 + Vector((0, 0, -z / 2))
    steps(a, top, q, 1.0)
    far1 = q + side * 2.2
    strip(a, q, far1, 1.0, rails=False)
    strip(a, q + side * 1.1 + down * 0.9, q + side * 1.1 + down * 3.1, 1.1, rails=False)
    turn = q + down * 2.1
    steps(a, turn, (*(turn - side * 7.4)[:2], 0.0), 1.0)
    fence(a, far1 - down * 1.0, far1 + down * 3.1)
    fence(a, q - down * 1.0, far1 - down * 1.0)
    fence(a, q + down * 3.1, far1 + down * 3.1)
    for k in (0.2, 2.0):
        s = q + side * k + down * 1.0
        a.tube([(s.x, s.y, 0), (s.x, s.y, s.z - 0.25)], 0.1, STEEL)
    CLEAR.append((tuple((q + down * 2)[:2]), 6.0))
    CLEAR.append((tuple((turn - side * 7)[:2]), 5.0))
    a.collide((0.4, 0.4, 3.9), ((q + side * 2.0 + down).x, (q + side * 2.0 + down).y, 1.95))
    # the covered walkway
    b0 = a2 + side * 1.9
    b1 = Vector((*loc(1371.9, 1727.85), NEW))
    m = Vector((*loc(1333.9, 1713.3), 0))
    m.z = OLD + (NEW - OLD) * (m - Vector((b0.x, b0.y, 0))).length / ((m - Vector((b0.x, b0.y, 0))).length + (b1 - m).length)
    pts = []
    for b, c in ((b0, m), (m, b1)):
        k = max(1, round((c - b).length / 6))
        pts += [tuple(b + (c - b) * i / k) for i in range(k)]
    pts.append(tuple(b1))
    ribbon(a, pts, [(2.0, 0), (-2.0, 0), (-2.0, -0.5), (2.0, -0.5)], DECK)
    ribbon(a, pts, [(2.45, 3.2), (2.45, 3.45), (-2.45, 3.45), (-2.45, 3.2)], PLASTER)
    hulls(a, pts, -2.2, 2.2, -0.5, 0)
    hulls(a, pts, -2.3, 2.3, 3.2, 3.5)
    left = sides(pts)
    for s in (-1, 1):
        ribbon(a, pts, [(s * 2.0, -0.1), (s * 2.0, 1.0), (s * 2.1, 1.0), (s * 2.1, -0.1)], PLASTER)
        ribbon(a, pts, [(s * 2.04, 1.0), (s * 2.04, 3.2), (s * 2.06, 3.2), (s * 2.06, 1.0)], 'M_Polycarbonate')
        hulls(a, pts, s * 2.0, s * 2.12, 0, 3.2)
        for p, n in zip(pts, left):
            a.box((0.09, 0.09, 3.3), (p[0] + n[0] * s * 2.05, p[1] + n[1] * s * 2.05, p[2] + 1.6), STEEL)
    for i in range(3, len(pts) - 1, 3):
        p = pts[i]
        if i % 9 == 3:
            a.lamp(p[0], p[1], p[2] + 3.05, 20, 11)
        a.cyl(0.4, p[2] - 0.5, (p[0], p[1], (p[2] - 0.5) / 2), CONC, seg=14)
        a.collide((0.7, 0.7, p[2] - 0.5), (p[0], p[1], (p[2] - 0.5) / 2))
        CLEAR.append(((p[0], p[1]), 2.5))
    return a0, a2, top, q, turn, turn - side * 7.4, side, down, pts


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    a = Place(NAME, 'Landmarks', 60000)
    pts = line()
    print('   footbridge', round(pts[-1][3]), 'm, top of the arch', round(arch_point(0).z, 1))
    deck(a, pts)
    arch(a)
    stays(a, pts)
    legs(a, pts)
    pt = spiral(a, pts)
    a0, a2, top, q, turn, foot, side, down, tube = car_park(a)
    for s in range(20, int(pts[-1][3]), 36):
        p = at(pts, s)
        i = min(range(len(pts)), key=lambda j: abs(pts[j][3] - s))
        n = sides(pts)[i]
        x, y = p.x + n[0] * 2.45, p.y + n[1] * 2.45
        a.tube([(x, y, p.z + 1.1), (x, y, p.z + 3.6), (x - n[0] * 0.8, y - n[1] * 0.8, p.z + 3.7)], 0.04, STEEL, seg=6)
        a.box((0.35, 0.35, 0.06), (x - n[0] * 0.8, y - n[1] * 0.8, p.z + 3.67), LAMP)
        a.lamps.append((x - n[0] * 0.8, y - n[1] * 0.8, p.z + 3.55, 25, 13))
    r = (0.28, 1.85)
    # keeps outside the lower corridors: a walk down the spiral
    down_the_stair = [pt(2.35, k, 0)[:2] for k in range(0, 59)]
    ways = {
        'deck': (*r, pts[0][2], [p[:2] for p in pts[:-1]]),
        'spiral stair': (*r, pts[0][2], [pts[0][:2], *down_the_stair]),
        'corner, covered walkway': (*r, OLD, [pts[-2][:2], a0[:2], a2[:2], *[p[:2] for p in tube]]),
        'stair of the car park': (*r, OLD, [a0[:2], (top - side * 1.9)[:2], top[:2], q[:2], (q + side * 1.1)[:2], (q + side * 1.1 + down * 2.1)[:2], turn[:2], foot[:2]]),
    }
    views = {
        'Side': ((60, -10, 25), (70, -190, 30), 24),
        'Deck': ((60, -28, 14), (-48, 19, 12.2), 20),
        'Foot': ((0, 0, 30), (-75, 45, 3), 22),
        'Market': ((-60, 22, 5), (-85, 45, 5), 24),
        'Car_Park': ((300, -65, 5), (265, -100, 14), 22),
        'Above': ((60, -20, 10), (-40, 120, 110), 26),
    }
    big = (-150, 480, -160, 80)

    def put():
        place(NAME, FRAME, world, None, [], None, [], a.lamps, keep=CLEAR)
        path = nt.ART / 'placements.json'
        d = json.loads(path.read_text(encoding='utf-8'))
        d['landmarks'][NAME]['hides'] = 'Arco_Olimpico'
        d['landmarks'][NAME]['replaces'] = [[921.8, 1609.5]]  # OpenStreetMap has the arch among the buildings
        path.write_text(json.dumps(d, indent=2) + '\n', encoding='utf-8')
    run(args, a, ways, [big], views, 'Arco_Olimpico', put, below=-0.05)


if __name__ == '__main__':
    main()
