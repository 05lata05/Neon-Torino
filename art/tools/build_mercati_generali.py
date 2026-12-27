"""Former wholesale fruit market (Umberto Cuzzi, 1932-34), via Giordano Bruno (A8): two halls of parabolic arches, to walk through. From the root:
    blender --background --python art/tools/build_mercati_generali.py      (-- View [View]: only those pictures; -- none: only the files)

Real data (art/refs/Mercati_Generali/STUDY.md): outline of halls, middle pavilion and entrance from OpenStreetMap (ways 186031234, 186031235,
186031236 and the building on via Giordano Bruno); seven aisles of parabolic arches of reinforced concrete per hall, 12.8 m apart, read on the aerial photo of
2010; flat tops, stepped roofs between the aisles, glazing set back behind the first arches, entrance with two gates and an oval tower with
balconies and a sundial from photographs that were looked at and never copied. Heights (arches 9.4 m, tower 25 m) judged from a person in the picture: good to
about 10%.
Invented: distance between the arches along the aisles (8.3 m), openings in the glass (the halls have stood empty and closed for years), bare inside, shells of
the middle pavilion (closed), colours of the plaster, lamps. No graffiti.

Frame: x along the ends of the halls towards the railway, y north along the aisles, z = 0 the street; pivot in the middle of the south end of the north hall.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_art as nt  # noqa: E402
from pool_parts import CONC, DARK, DECK, STEEL, Place, place, run  # noqa: E402

NAME = 'SM_Mercati_Generali'
FRAME = (829.0, 1537.0), (-0.371, 0.9286)
WALL, ROOF, LAMP, PLINTH = 'M_Plaster_Cream', 'M_Roof_Flat', 'M_Light_White', 'M_Plaster_Ochre'
P = 0.05
PITCH, AISLES, LONG = 12.83, 7, 99.0
HALF, TOP, STEP, LOW = 4.6, 9.4, 6.9, 4.7     # an aisle: half width of its flat top, heights of its roofs
RISE, FOOT = 8.4, 4.25                        # parabola: height, half span at the ground
FRAMES = 13
HALLS = [(0.0, 1), (-68.2, -1)]               # y of the end on the square, way the aisles run


def world(x, y):
    (cx, cy), f = FRAME
    return cx + f[1] * x - f[0] * y, cy - f[0] * x - f[1] * y


def inner(z):
    return FOOT * math.sqrt(max(0.0, 1 - z / RISE))


def arch(a, c, y):
    """One frame: two legs that grow into a flat-topped block."""
    d = 0.24
    zs = [0, 1.2, 2.4, 3.6, 4.8, 6.0, STEP, 7.6, 8.0, 8.24, 8.36, RISE]
    for s in (-1, 1):
        ins = [(c + s * inner(z), z) for z in zs] + [(c, TOP)]
        outs = [(c + s * (min(HALF, inner(z) + 0.42 + 0.1 * z / STEP) if z < STEP else HALF), z) for z in zs[:-1]] + [(c + s * HALF, TOP), (c, TOP)]
        for (p, q), (r, t) in zip(zip(ins, outs), zip(ins[1:], outs[1:])):
            for yy, flip in ((y - d, s < 0), (y + d, s > 0)):
                ring = [(p[0], yy, p[1]), (q[0], yy, q[1]), (t[0], yy, t[1]), (r[0], yy, r[1])]
                ring = [v for i, v in enumerate(ring) if v not in ring[:i]]
                if len(ring) > 2:
                    a.quad(ring[::-1] if flip else ring, CONC)
            for (u, v), out in (((p, r), False), ((q, t), True)):
                if math.dist(u, v) < 1e-6 or (not out and v[1] == TOP):
                    continue
                ring = [(u[0], y - d, u[1]), (u[0], y + d, u[1]), (v[0], y + d, v[1]), (v[0], y - d, v[1])]
                a.quad(ring if (s > 0) == out else ring[::-1], CONC)
        a.collide_hull([(c + s * x, y + k, z) for x, z in ((FOOT, 0), (FOOT + 0.45, 0), (inner(4.8), 4.8), (HALF, 4.8)) for k in (-d, d)])


def hall(a, y0, way):
    """Aisles from y0, `way` metres of sign; the end on the square and the far one are alike."""
    def Y(v):
        return y0 + way * v
    edge = PITCH * AISLES / 2
    a.block(-54.65, 54.65, Y(0), Y(LONG + 0.4), -0.3, P, DECK)  # a little past the hole in the ground
    glass0, glass1 = 5.2, LONG - 5.2
    for i in range(AISLES):
        c = -edge + PITCH * (i + 0.5)
        for k in range(FRAMES):
            arch(a, c, Y(0.24 + (LONG - 0.48) * k / (FRAMES - 1)))
        a.block(c - HALF - 0.12, c + HALF + 0.12, Y(-0.25), Y(LONG + 0.25), TOP, TOP + 0.22, CONC)
        a.block(c - 2.2, c + 2.2, Y(3), Y(LONG - 3), TOP + 0.22, TOP + 0.4, 'M_Glass_Dark', False)
        for s in (-1, 1):                     # upright windows under the flat top
            x = c + s * (HALF - 0.1)
            a.block(x - 0.03, x + 0.03, Y(0.5), Y(LONG - 0.5), STEP + 0.2, TOP - 0.25, DARK, False)
            a.block(x - 0.08, x + 0.08, Y(0.5), Y(LONG - 0.5), TOP - 0.28, TOP, CONC, False)
        # glass at both ends, with an open door
        for v in (glass0, glass1):
            y = Y(v)
            n = 8
            for k in range(n):
                z0, z1 = RISE * k / n, RISE * (k + 1) / n
                w0, w1 = inner(z0), inner(z1)
                for s in (-1, 1):
                    gap = 1.5 if z1 <= 3.2 else 0.0
                    if w0 > gap:
                        ring = [(c + s * gap, y, z0), (c + s * w0, y, z0), (c + s * max(w1, gap), y, z1), (c + s * gap, y, z1)]
                        ring = ring if math.dist(ring[2], ring[3]) > 1e-3 else ring[:3]
                        a.quad(ring, DARK, both=True)
            for x in (-3, -1.5, 0, 1.5, 3):
                top = RISE * (1 - (x / FOOT) ** 2)
                a.block(c + x - 0.04, c + x + 0.04, y - 0.06, y + 0.06, 3.15 if x == 0 else 0, top, STEEL, False)
            for z in (3.15, 5.4):
                a.block(c - inner(z), c + inner(z), y - 0.05, y + 0.05, z - 0.04, z + 0.04, STEEL, False)
            for s in (-1, 1):
                a.collide((FOOT - 1.5, 0.12, 3.15), (c + s * (FOOT + 1.5) / 2, y, 1.57))
            a.collide((2 * FOOT, 0.12, RISE - 3.15), (c, y, (RISE + 3.15) / 2))
        for v in (18, 49.5, 81):
            a.lamp(c, Y(v), 7.6, 45, 17)
    for i in range(AISLES + 1):               # between two aisles
        m = -edge + PITCH * i
        x0, x1 = (m - (PITCH / 2 - HALF) if i else m - 0.4), (m + (PITCH / 2 - HALF) if i < AISLES else m + 0.4)
        a.block(x0, x1, Y(1.0), Y(LONG - 1.0), STEP, STEP + 0.22, CONC)
        for e in (0, LONG - 4.4):             # lower roofs at the ends, on small pillars
            a.block(x0, x1, Y(e), Y(e + 4.4), LOW, LOW + 0.24, CONC)
        if 0 < i < AISLES:
            for v in (glass0, glass1):
                a.block(m - 2.0, m + 2.0, Y(v) - 0.05, Y(v) + 0.05, 0, STEP, DARK)
                for x in (-2, -1, 0, 1, 2):
                    a.block(m + x - 0.04, m + x + 0.04, Y(v) - 0.09, Y(v) + 0.09, 0, STEP, STEEL, False)
    for s in (-1, 1):                         # low wings along the long sides
        x0, x1 = sorted((s * edge, s * (edge + 9.0)))
        a.block(x0, x1, Y(5.2), Y(LONG - 5.2), 0, 4.3, WALL)
        a.block(x0 - 0.2, x1 + 0.2, Y(0.2), Y(LONG - 0.2), 4.3, 4.6, CONC)
        out = s * (edge + 9.02)
        for k in range(14):
            y = Y(8 + 6.1 * k)
            a.block(out - 0.03, out + 0.03, y, y + 3.6, 1.1, 3.4, DARK, False)
            for q in (0, 0.9, 1.8, 2.7, 3.6):
                a.block(out - 0.05, out + 0.05, y + q - 0.03, y + q + 0.03, 1.1, 3.4, STEEL, False)
        for v in (0.6, LONG - 0.6):
            for x in (x0 + 0.4, (x0 + x1) / 2, x1 - 0.4):
                a.block(x - 0.2, x + 0.2, Y(v) - 0.2, Y(v) + 0.2, 0, 4.3, CONC)


def pavilion(a):
    """The closed building in the middle of the square: glass under concrete shells."""
    x0, x1, y0, y1 = -24.5, 33.5, -54.5, -13.8
    a.block(x0 + 1.5, x1 - 1.5, y0 + 1.5, y1 - 1.5, 0, 6.2, DARK)
    for x in range(int(x0) + 2, int(x1), 3):
        for y in (y0 + 1.45, y1 - 1.45):
            a.block(x - 0.05, x + 0.05, y - 0.05, y + 0.05, 0, 6.2, STEEL, False)
    n = 5
    w = (x1 - x0) / n
    for i in range(n):
        rows = []
        for k in range(9):
            t = k / 8
            z = 6.0 + 2.6 * (1 - (1 - t) ** 2)
            rows.append([(x0 + w * (i + t), y0, z), (x0 + w * (i + t), y1, z)])
        a.grid(rows, ROOF, flip=False)
        a.grid([[(x, y, z - 0.25) for x, y, z in r] for r in rows], CONC, flip=True)
        a.block(x0 + w * (i + 1) - 0.12, x0 + w * (i + 1), y0, y1, 6.0, 8.6, DARK, False)
        for y in (y0, y1):
            for r, q in zip(rows, rows[1:]):
                b, c = r[0 if y == y0 else 1], q[0 if y == y0 else 1]
                a.quad([b, c, (c[0], c[1], 5.75), (b[0], b[1], 5.75)], CONC, both=True)
    a.collide((x1 - x0, y1 - y0, 2.8), ((x0 + x1) / 2, (y0 + y1) / 2, 7.2))


def oval(cx, cy, rx, ry, n=28):
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def entrance(a):
    """Two low blocks with rounded corners, a roof between them over two gates, the tower in the middle."""
    x0, x1 = -55.4, -39.6
    for y0, y1, end in ((-21, -0.6, -1), (-67.6, -47, 1)):
        a.block(x0 + 3, x1, y0, y1, 0, 5.0, PLINTH)
        lo, hi = (y0 + 3, y1) if end < 0 else (y0, y1 - 3)
        a.block(x0, x0 + 3, lo, hi, 0, 5.0, PLINTH)
        cy = lo if end < 0 else hi            # rounded corner towards the gate
        ring = [(x0 + 3 - 3 * math.cos(t), cy + end * 3 * math.sin(t)) for t in [math.pi / 2 * k / 8 for k in range(9)]]
        for p, q in zip(ring, ring[1:]):
            f = [(p[0], p[1], 0), (q[0], q[1], 0), (q[0], q[1], 5.0), (p[0], p[1], 5.0)]
            a.quad(f, PLINTH, both=True)
        a.collide_hull([(x, y, z) for x, y in ring + [(x0 + 3, cy)] for z in (0, 5.0)])
        a.block(x0 - 0.3, x1 + 0.2, y0 - 0.2, y1 + 0.2, 5.0, 5.3, CONC)
        for k in range(3):
            y = lo + 2.4 + 5.0 * k
            a.block(x0 - 0.04, x0 + 0.02, y, y + 3.6, 1.2, 3.3, DARK, False)
            for q in range(5):
                a.block(x0 - 0.06, x0, y + 0.9 * q - 0.03, y + 0.9 * q + 0.03, 1.2, 3.3, STEEL, False)
    a.block(-53.6, -42.0, -47, -21, 4.9, 5.25, CONC)
    for y0, y1 in ((-38.6, -29.4),):          # foot of the tower
        a.block(-51.6, -43.6, y0, y1, 0, 4.9, PLINTH)
        a.block(-51.64, -51.6, -35, -33.6, 0, 3.4, DARK, False)
    for y in (-41.2, -26.6):
        for x in (-52.8, -42.8):
            a.block(x - 0.2, x + 0.2, y - 0.2, y + 0.2, 0, 4.9, CONC)
    # tower: an oval shaft, balconies on both sides
    cx, cy, h = -47.6, -34.0, 25.0
    ring = oval(cx, cy, 3.9, 2.5)
    a.prism([(x - cx, y - cy) for x, y in ring], h - 5.2, WALL, axis='z', at=(cx, cy, (h + 5.2) / 2), smooth=False)
    big = oval(cx, cy, 4.1, 2.7)
    a.prism([(x - cx, y - cy) for x, y in big], 0.35, CONC, axis='z', at=(cx, cy, h + 0.17), smooth=False)
    a.collide_hull([(x, y, z) for x, y in ring[::3] for z in (5.2, h)])
    for s in (-1, 1):
        for k in range(5):
            z = 6.4 + 3.5 * k
            y0, y1 = sorted((cy + s * 2.2, cy + s * 3.9))
            a.block(cx - 0.6, cx + 3.2, y0, y1, z, z + 0.2, CONC, False)
            a.block(cx - 0.6, cx + 3.2, cy + s * 3.86 - 0.05, cy + s * 3.86 + 0.05, z + 0.2, z + 1.25, WALL, False)
            for x in (cx - 0.6, cx + 3.2):
                a.block(x - 0.05, x + 0.05, y0, y1, z + 0.2, z + 1.25, WALL, False)
            a.block(cx + 0.3, cx + 1.8, min(cy + s * 2.42, cy + s * 2.5), max(cy + s * 2.42, cy + s * 2.5), z + 0.2, z + 2.4, DARK, False)
    a.cyl(0.05, 6.0, (cx, cy, h + 3.2), STEEL, seg=8)
    sx, sz = cx - 3.97, 21.6                   # sundial
    for k in range(12):
        t = 2 * math.pi * k / 12
        p, q = (sx, cy + 0.55 * math.cos(t), sz + 0.55 * math.sin(t)), (sx, cy + 0.95 * math.cos(t), sz + 0.95 * math.sin(t))
        a.tube([p, q], 0.04, STEEL, seg=4)
    a.tube([(sx, cy, sz - 0.5), (sx - 0.5, cy, sz + 0.35)], 0.03, STEEL, seg=4)
    for z in (9.5, 13.0, 16.5):
        a.block(cx - 3.93, cx - 3.86, cy - 0.12, cy + 0.12, z, z + 1.1, DARK, False)
    for y in (-26.0, -42.0):
        a.lamp(-47.6, y, 4.7, 26, 12)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    a = Place(NAME, 'Landmarks', 90000)
    for y0, way in HALLS:
        hall(a, y0, way)
    pavilion(a)
    entrance(a)
    a.block(-55.45, 54.65, -68.2, 0.0, -0.3, P - 0.01, DECK)
    r, tall = 0.3, 1.9
    mid = PITCH
    ways = {
        'north hall, middle aisle': (r, tall, P, [(0, -6), (0, 105)]),
        'south hall, middle aisle': (r, tall, P, [(0, -62), (0, -172)]),
        **{'north hall, aisle %d' % i: (r, tall, P, [(mid * i, -6), (mid * i, 30)]) for i in (-3, -1, 2, 3)},
        'across the north hall': (r, tall, P, [(0, 12), (6.4, 12), (12.8, 12), (38.4, 12), (-38.4, 12)]),
        'gate north': (r, tall, 0.0, [(-60, -24.5), (-36, -24.5), (-34, -8)]),
        'gate south': (r, tall, 0.0, [(-60, -43), (-36, -43), (-34, -60)]),
    }
    views = {
        'Arches': ((-6, 0, 5), (22, -11, 6.5), 22),
        'Gate': ((-47, -34, 9), (-84, -58, 2.5), 22),
        'Above': ((0, -30, 0), (-120, -170, 95), 26),
        'Inside': ((0, 60, 4), (1.5, 8, 1.8), 18),
    }
    site = [(-55.4, 0.3), (-55.4, -68.5), (-54.6, -167.6), (54.6, -167.6), (54.6, -68.5), (54.6, 99.3), (-54.6, 99.3), (-54.6, 0.3)]

    def put():
        place(NAME, FRAME, world, 'Mercati_Generali', [], site, site, a.lamps, keep=[((-60, -24.5), 5), ((-60, -43), 5)])
        path = nt.ART / 'placements.json'
        d = json.loads(path.read_text(encoding='utf-8'))
        here = d['landmarks'][NAME]
        here.pop('replacesLandmarks', None)
        here['replaces'] = [[round(v, 1) for v in world(*p)] for p in ((0, 50), (0, -118), (4.5, -34), (-47, -10))]
        path.write_text(json.dumps(d, indent=2) + '\n', encoding='utf-8')
    outside = [(-200, -55.21, -200, 150), (-55.3, 200, 99.0, 150), (-55.3, 200, -200, -167.2)]
    run(args, a, ways, outside, views, 'Mercati_Generali', put, below=-0.31)


if __name__ == '__main__':
    main()
