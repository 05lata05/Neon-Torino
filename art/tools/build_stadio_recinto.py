"""Around the Stadio Olimpico Grande Torino (A7): fences, gates, entrance shelters with turnstiles, Piazzale Grande Torino.

    blender --background --python art/tools/build_stadio_recinto.py         (or plain Python with bpy)
    python tools/street_scene.py --layout                                    (afterwards: lamps, no cars in front of the gates)

Real data, OpenStreetMap (metres [east, south] from the export's origin): every fence, wall and gate around the stadium
(ways 815706800-815706840, 815710502-815710511), the seven entrance shelters (roofs 815706805, 807, 812, 836, 837, 815710503, 506: they take the
place of the generated volumes) and the outline of Piazzale Grande Torino (way 48053304), paved with concrete slabs. The
ticket offices (815706822, 834, 815710504, 505) stay the generated buildings.
Invented details, because no photo could be looked at up close: height of the fences (2.6 m) and their kind (steel posts and
wire on a low concrete wall), which gates stand open, how many turnstiles there are, where and how they look,
the poles of the shelters, their lamps, the light at the foot of the Torre Maratona and of the cauldron. No clubs, no sponsors, no advertising.

Frame: x = east, y = north, pivot = C.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)
from mathutils.geometry import tessellate_polygon  # noqa: E402

import nt_art as nt  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

NAME = 'SM_Stadio_Recinto'
C = (260.0, 520.0)
FENCES = [
    [(331.9, 718.8), (331.4, 719.8), (305.7, 706.9), (310.7, 696.7)], [(303.1, 692.9), (301.3, 697.3)],
    [(150.0, 624.4), (146.9, 624.2), (147.0, 626.6), (89.8, 599.2), (94.0, 591.0), (144.9, 488.8), (148.6, 488.9)],
    [(146.9, 624.2), (147.1, 617.6), (94.0, 591.0)], [(282.4, 690.4), (310.5, 633.9), (307.6, 629.4)],
    [(300.5, 636.4), (304.1, 640.6), (283.2, 681.9), (282.4, 690.4)], [(303.1, 692.9), (333.1, 631.8), (321.5, 626.3), (344.3, 579.6)],
    [(344.3, 579.6), (345.7, 573.8), (363.6, 490.0), (386.3, 443.5)], [(345.7, 573.8), (338.4, 572.8), (335.7, 572.5)], [(419.6, 441.9), (421.9, 443.0)],
    [(345.7, 409.2), (350.3, 402.4), (379.5, 416.6), (385.8, 437.5)], [(280.2, 377.3), (283.2, 371.1), (326.0, 391.9), (324.2, 395.8)],
    [(334.4, 410.6), (328.3, 417.9), (329.6, 451.5), (329.3, 453.6), (326.3, 454.5)]]
WALL = [(307.9, 390.0), (316.9, 394.2)]
GATES = [[(282.4, 690.4), (278.1, 688.3)], [(292.0, 695.0), (282.4, 690.4)], [(310.7, 696.7), (303.1, 692.9)],
         [(156.4, 624.4), (150.0, 624.4)], [(171.0, 635.9), (166.4, 633.6)], [(344.3, 579.6), (351.9, 583.4)], [(335.7, 572.5), (328.4, 571.7)],
         [(387.7, 439.2), (393.0, 437.3)], [(385.9, 443.1), (380.1, 445.1)], [(377.3, 446.0), (371.7, 448.0)], [(326.3, 454.5), (319.3, 456.6)],
         [(156.4, 473.4), (159.0, 468.3)], [(148.6, 488.9), (153.6, 489.0)], [(267.9, 371.3), (272.1, 373.3)], [(316.9, 394.2), (320.8, 396.1)]]
# the shelters: outline, line of the turnstiles, their number in each group, metres left at both ends for a gate for vehicles
SHELTERS = [
    ([(241.8, 361.0), (207.4, 372.5), (207.8, 374.3), (209.3, 377.8), (236.7, 368.6), (243.3, 366.4), (242.0, 362.8)], (207.8, 374.3), (242.0, 362.8), [8, 8], 4.6),
    ([(345.8, 412.0), (353.5, 435.5), (357.2, 438.6), (355.9, 438.7), (353.9, 442.7), (353.9, 441.7), (353.2, 440.0), (351.7, 438.9), (350.0, 438.6),
      (348.4, 438.7), (347.6, 438.5), (347.2, 437.7), (339.3, 412.9), (342.3, 411.8)], (342.3, 411.8), (350.0, 435.2), [9], 4.6),
    ([(192.9, 394.7), (194.7, 395.6), (197.5, 397.0), (161.3, 469.5), (159.0, 468.3), (156.7, 467.1)], (194.7, 395.6), (159.0, 468.3), [8, 8, 8], 0),
    ([(153.2, 472.0), (156.4, 473.4), (162.4, 476.1), (160.2, 480.9), (161.2, 523.1), (154.4, 523.3), (153.6, 489.0)], (157.1, 486.0), (157.8, 523.2), [6], 0),
    ([(167.8, 630.6), (166.4, 633.6), (165.5, 635.6), (156.5, 631.4), (156.5, 628.8), (156.4, 624.4), (154.7, 544.1), (159.0, 544.1), (160.7, 627.2)],
     (156.5, 628.8), (166.4, 633.6), [], 0),
    ([(279.0, 686.5), (278.1, 688.3), (276.8, 690.9), (170.0, 637.8), (171.0, 635.9), (172.3, 633.4), (237.4, 665.8)], (171.0, 635.9), (278.1, 688.3), [8, 8, 8, 8], 0),
    ([(292.8, 693.3), (292.0, 695.0), (290.6, 698.0), (299.1, 702.0), (300.5, 699.0), (301.3, 697.3)], (292.0, 695.0), (300.5, 699.0), [4], 0)]
SQUARE = [(195.1, 388.2), (196.8, 388.8), (197.1, 389.4), (206.0, 372.2), (207.4, 372.5), (244.7, 360.0), (280.2, 377.3), (283.2, 371.1),
          (326.0, 391.9), (324.2, 395.8), (328.9, 398.1), (327.7, 400.5), (345.7, 409.2), (345.8, 412.0), (353.5, 435.5), (357.2, 438.6),
          (366.0, 442.8), (367.8, 444.3), (368.8, 443.7), (370.3, 444.1), (371.7, 448.0), (377.3, 446.0), (376.0, 442.6), (376.3, 441.5),
          (377.3, 440.8), (378.7, 441.2), (380.1, 445.1), (385.7, 443.1), (384.6, 439.3), (384.8, 438.2), (386.3, 437.5), (387.3, 438.0),
          (387.7, 439.2), (393.0, 437.3), (393.1, 435.6), (393.8, 434.5), (395.1, 434.0), (396.5, 434.1), (411.6, 441.3), (412.8, 438.7),
          (581.4, 519.8), (593.0, 500.4), (586.5, 487.6), (583.3, 487.1), (528.9, 460.5), (541.2, 435.4), (447.1, 389.8), (442.6, 387.0),
          (328.0, 331.2), (315.5, 356.6), (230.9, 315.2)]
H, BASE = 2.6, 0.35
PAVED = 0.088  # over the generic sidewalks (0.05) and roads (0.08) of the export
CONCRETE, STEEL, BLACK, WIRE, GREEN = 'M_Concrete_Stadium', 'M_Metal_Grey', 'M_Metal_Black', 'M_Chain_Link', 'M_Metal_DarkGreen'
GLASS, WHITE, LIGHT, BLUE, RED = 'M_Glass_Dark', 'M_Paint_White', 'M_Light_White', 'M_Paint_Blue', 'M_Light_Red'


def xy(p):
    return p[0] - C[0], -(p[1] - C[1])


class Run:
    """A straight line on the ground: u along it from p, v to its left."""

    def __init__(self, p, q):
        self.p, self.q = p, q
        self.len = math.dist(p, q)
        self.d = ((q[0] - p[0]) / self.len, (q[1] - p[1]) / self.len)
        self.n = (-self.d[1], self.d[0])
        self.deg = math.degrees(math.atan2(self.d[1], self.d[0]))

    def at(self, u, v=0.0, z=0.0):
        return self.p[0] + self.d[0] * u + self.n[0] * v, self.p[1] + self.d[1] * u + self.n[1] * v, z

    def box(self, a, u0, u1, v0, v1, z0, z1, mat, solid=False, **kw):
        a.box((u1 - u0, v1 - v0, z1 - z0), self.at((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2), mat, rot=(0, 0, self.deg), **kw)
        if solid:
            a.collide_hull([self.at(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)])


def wire(a, r, u0, u1, z0, z1, v=0.0):
    a.quad([r.at(u0, v, z0), r.at(u1, v, z0), r.at(u1, v, z1), r.at(u0, v, z1)], WIRE, both=True,
           uvs=[(0, 0), (u1 - u0, 0), (u1 - u0, z1 - z0), (0, z1 - z0)])


def fence(a, p, q):
    r = Run(p, q)
    r.box(a, 0, r.len, -0.09, 0.09, -0.1, BASE, CONCRETE)
    n = max(1, round(r.len / 2.6))
    for i in range(n + 1):
        a.cyl(0.03, H - BASE + 0.05, r.at(r.len * i / n, 0, (H + BASE + 0.05) / 2), STEEL, seg=6)
    for z in (BASE + 0.12, H - 0.02):
        r.box(a, 0, r.len, -0.018, 0.018, z - 0.018, z + 0.018, STEEL)
    wire(a, r, 0, r.len, BASE, H)
    a.collide_hull([r.at(u, v, z) for u in (0, r.len) for v in (-0.09, 0.09) for z in (-0.1, H)])


def leaf(a, r, u0, u1):
    """A gate leaf: frame, crossbar, kick plate, wire."""
    for u in (u0 + 0.03, u1 - 0.03):
        r.box(a, u - 0.03, u + 0.03, -0.03, 0.03, 0.12, H - 0.1, GREEN)
    for z in (0.15, 1.25, H - 0.13):
        r.box(a, u0, u1, -0.025, 0.025, z - 0.03, z + 0.03, GREEN)
    r.box(a, u0 + 0.06, u1 - 0.06, -0.008, 0.008, 0.18, 0.62, GREEN)
    wire(a, r, u0, u1, 0.62, H - 0.13)
    a.collide_hull([r.at(u, v, z) for u in (u0, u1) for v in (-0.04, 0.04) for z in (0.1, H)])


def gate(a, p, q, is_open):
    r = Run(p, q)
    for u in (0.0, r.len):
        a.box((0.28, 0.28, H + 0.25), r.at(u, 0, (H + 0.05) / 2), CONCRETE, rot=(0, 0, r.deg), bevel=0.02)
        a.collide((0.28, 0.28, H + 0.2), r.at(u, 0, (H + 0.05) / 2))
    m = r.len / 2
    if not is_open:
        leaf(a, r, 0.16, m - 0.02)
        leaf(a, r, m + 0.02, r.len - 0.16)
        return
    for hinge, sign in ((0.16, 1), (r.len - 0.16, -1)):  # both leaves turned inwards by a little more than a right angle
        h = r.at(hinge)
        side = inside(r)
        angle = math.radians(r.deg) + (0 if sign > 0 else math.pi) + sign * side * math.radians(96)
        end = (h[0] + math.cos(angle) * (m - 0.18), h[1] + math.sin(angle) * (m - 0.18))
        leaf(a, Run(h[:2], end), 0.0, m - 0.18)


MIDDLE = xy((247.0, 532.0))  # the pitch


def inside(r):
    """+1 when the stadium is to the left of the run, -1 when to the right."""
    m = r.at(r.len / 2)
    return 1 if (MIDDLE[0] - m[0]) * r.n[0] + (MIDDLE[1] - m[1]) * r.n[1] > 0 else -1


def turnstile(a, r, u, number):
    """Full-height turnstile 1.5 m wide: a cage, a rotor with its arms, a lamp, its number."""
    for x in (u - 0.72, u + 0.72):
        for v in (-0.7, 0.7):
            r.box(a, x - 0.04, x + 0.04, v - 0.04, v + 0.04, 0, 2.35, STEEL)
        for z in (0.35, 0.75, 1.15, 1.55, 1.95):
            r.box(a, x - 0.018, x + 0.018, -0.7, 0.7, z - 0.018, z + 0.018, STEEL)
    r.box(a, u - 0.76, u + 0.76, -0.76, 0.76, 2.35, 2.62, BLUE, bevel=0.01)
    c = r.at(u + 0.22, 0)
    a.cyl(0.05, 2.35, (c[0], c[1], 1.175), STEEL, seg=8)
    for k in range(3):
        t = math.radians(r.deg + 40 + 120 * k)
        for z in (0.35, 0.75, 1.15, 1.55, 1.95):
            a.box((0.62, 0.035, 0.035), (c[0] + math.cos(t) * 0.33, c[1] + math.sin(t) * 0.33, z), STEEL, rot=(0, 0, math.degrees(t)))
    out = -inside(r)
    v = 0.765 * out
    r.box(a, u - 0.12, u + 0.12, min(v, v + 0.02 * out), max(v, v + 0.02 * out), 2.42, 2.55, RED if number % 3 else LIGHT)
    text(a, str(number), 0.22, r.at(u - 0.45, v + 0.012 * out, 2.485), (r.n[0] * out, r.n[1] * out, 0), WHITE, smooth=2)
    a.collide_hull([r.at(x, w, z) for x in (u - 0.76, u + 0.76) for w in (-0.76, 0.76) for z in (0, 2.6)])


def flat(a, ring, z0, z1, mat, under):
    """A slab with the outline ring (x, y)."""
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1])) < 0:
        ring = ring[::-1]
    for z, up, m in ((z1, True, mat), (z0, False, under)):
        pts = [Vector((x, y, z)) for x, y in ring]
        for tri in tessellate_polygon([pts]):
            p = [pts[i] for i in tri]
            if ((p[1] - p[0]).cross(p[2] - p[0]).z > 0) != up:
                p.reverse()
            a.quad(p, m)
    for p, q in zip(ring, ring[1:] + ring[:1]):
        a.quad([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], STEEL)


def shelter(a, ring, p, q, groups, way, first):
    """A roof on poles; under it groups of turnstiles with fence between them; at both ends a gate for vehicles, open."""
    r = Run(xy(p), xy(q))
    flat(a, [xy(c) for c in ring], 3.12, 3.36, WHITE, STEEL)
    out = -inside(r)
    look = (r.n[0] * out, r.n[1] * out, 0)
    if way:
        gate(a, r.at(0)[:2], r.at(way)[:2], True)
        gate(a, r.at(r.len - way)[:2], r.at(r.len)[:2], True)
    room = r.len - 2 * way
    done, number = way, first
    for g, count in enumerate(groups):
        middle = way + room * (g + 0.5) / len(groups)
        u0 = middle - count * 0.8
        if u0 - done > 0.4:
            fence(a, r.at(done)[:2], r.at(u0)[:2])
        for k in range(count):
            turnstile(a, r, u0 + 0.8 + 1.6 * k, number)
            number += 1
        done = u0 + count * 1.6
        text(a, 'INGRESSO', 0.3, r.at(middle, 0.775 * out, 2.86), look, BLUE, smooth=2)
        r.box(a, middle - 1.1, middle + 1.1, 0.70 * out - 0.02, 0.70 * out + 0.02, 2.66, 3.06, WHITE)
        for u in (u0 + 1.2, done - 1.2):
            r.box(a, u - 0.6, u + 0.6, -0.08, 0.08, 3.08, 3.12, LIGHT)
    if r.len - way - done > 0.4:
        fence(a, r.at(done)[:2], r.at(r.len - way)[:2])
    for c in [xy(c) for c in poles(ring)]:
        a.box((0.1, 0.1, 3.14), (c[0], c[1], 1.57), STEEL, rot=(0, 0, r.deg))
        a.collide((0.1, 0.1, 3.14), (c[0], c[1], 1.57))
    return number


def poles(ring):
    """[east, south] of the poles: along the long sides of the outline, 0.35 m inside, one every 6 m or so."""
    m = (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
    out = []
    for p, q in zip(ring, ring[1:] + ring[:1]):
        n = math.dist(p, q)
        if n < 9:
            continue
        d = ((q[0] - p[0]) / n, (q[1] - p[1]) / n)
        v = (-d[1], d[0])
        s = 1 if (m[0] - p[0]) * v[0] + (m[1] - p[1]) * v[1] > 0 else -1
        k = max(1, round((n - 1) / 6))
        out += [(p[0] + d[0] * (0.5 + (n - 1) * i / k) + v[0] * 0.35 * s, p[1] + d[1] * (0.5 + (n - 1) * i / k) + v[1] * 0.35 * s) for i in range(k + 1)]
    return out


def square(a):
    ring = [xy(p) for p in SQUARE]
    pts = [Vector((x, y, PAVED)) for x, y in ring]
    for tri in tessellate_polygon([pts]):
        p = [pts[i] for i in tri]
        if (p[1] - p[0]).cross(p[2] - p[0]).z < 0:
            p.reverse()
        a.quad(p, CONCRETE)


def lights():
    """[east, south, height, candelas, reach]: under the roofs, at the foot of tower and cauldron."""
    out = []
    for _, p, q, groups, way in SHELTERS:
        n, w = len(groups), way / math.dist(p, q)
        for k in range(n):
            t = w + (1 - 2 * w) * (k + 0.5) / n
            out.append([round(p[0] + (q[0] - p[0]) * t, 1), round(p[1] + (q[1] - p[1]) * t, 1), 2.95, 40, 11])
    for e, s, z in ((359.0, 436.0, 5.0), (367.0, 448.0, 5.0), (351.0, 449.0, 5.0), (359.0, 436.5, 20.0)):
        out.append([e, s, z, 260, 24])
    for e, s, z in ((245.5, 402.0, 5.0), (241.0, 393.0, 8.0), (250.0, 393.0, 8.0)):
        out.append([e, s, z, 220, 24])
    return out


def build():
    a = Asset(NAME, 'Landmarks', 90000)
    square(a)
    for line in FENCES:
        for p, q in zip(line, line[1:]):
            fence(a, xy(p), xy(q))
    r = Run(xy(WALL[0]), xy(WALL[1]))
    r.box(a, 0, r.len, -0.15, 0.15, -0.1, 2.4, CONCRETE, solid=True)
    for i, (p, q) in enumerate(GATES):
        gate(a, xy(p), xy(q), math.dist(p, q) > 5 or i == 13)
    number = 1
    for ring, p, q, groups, way in SHELTERS:
        number = shelter(a, ring, p, q, groups, way, number)
    return a


def inner(ring):
    """A point inside the outline, [east, south]: in the middle of its biggest triangle."""
    pts = [Vector((x, y, 0)) for x, y in ring]
    best = max(tessellate_polygon([pts]), key=lambda t: (pts[t[1]] - pts[t[0]]).cross(pts[t[2]] - pts[t[0]]).length)
    return [round(sum(pts[i][k] for i in best) / 3, 1) for k in (0, 1)]


def main():
    nt.reset()
    a = build()
    a.export()
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    old['landmarks'][NAME] = dict(at=list(C), front=[0.0, 1.0], hides='Ingressi', replaces=[inner(s[0]) for s in SHELTERS])
    clear = [[round((p[0] + q[0]) / 2, 1), round((p[1] + q[1]) / 2, 1), round(math.dist(p, q) / 2 + 2, 1)] for p, q in GATES + [s[1:3] for s in SHELTERS]]
    old.setdefault('props', {})[NAME] = dict(keepClear=clear, lights=lights(), instances={})
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')
    a.place()
    nt.save('Stadio_Recinto')
    nt.write_qa('A7_Stadio_Recinto', [a])
    x, y = xy((224, 352))
    nt.studio((x + 2, y - 18, 1.9), (x, y, 1.8), 24, sun=(50, 0, 30))
    nt.render(nt.ART / 'renders' / 'A7_Stadio_Turnstiles.jpg', (1100, 700), 16)
    x, y = xy((170, 420))
    nt.camera((x + 14, y - 6, 2.0), (x, y, 1.8), 24)
    nt.render(nt.ART / 'renders' / 'A7_Stadio_Square.jpg', (1100, 700), 16)


if __name__ == '__main__':
    main()
