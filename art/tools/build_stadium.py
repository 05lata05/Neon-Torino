"""Stadio Olimpico Grande Torino, Torre Maratona and the 2006 Olympic cauldron (A5).

    blender --background --python art/tools/build_stadium.py      (or plain Python with bpy)

Real data: outer and inner outlines of the stands, the pitch, the tower's outline and height (40 m), the cauldron's
position and height (57 m) from OpenStreetMap (data/torino.json, landmarks). From the photos looked at (Wikimedia
Commons, "StadioGrandeTorinoCurvaPrimavera", "Stadio Olimpico di Torino"): a continuous roof on steel trusses with the
inner third see-through, three rings of stands, white seats, glass barrier around the pitch, floodlights on the inner
edge; outside, the leaning concrete underside of the stands with its ribs, a glazed strip and a red band below it and white masts with
cables that hold the roof ("Piazza d'Armi visioni" and three more photos of
the category, one from piazzale Grande Torino); the tower as a tall block with
light corners and a dark ribbed middle over a base with an arched door ("Piazza d'Armi visioni").
The stands can be walked on and the west side is hollow: what is inside is in stadio_inside.py, with its own sources.
Invented details: every height of the stands and of the roof, stairs, gates, the cauldron as a bundle of leaning tubes.

City-aligned models: Blender +X = east, +Y = north. Positions: art/placements.json.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

DATA = json.loads((nt.ART.parent / 'data' / 'torino.json').read_text(encoding='utf-8'))['L']
CONCRETE, STEEL, SEATS, GLASS = 'M_Concrete_Stadium', 'M_Metal_Grey', 'M_Paint_White', 'M_Glass_Dark'
N = 72


def centre(ring):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


C = centre(DATA['stadium']['outer'])


def ray(ring, t):
    """Point where the ray from the stadium's centre at angle t (east-north) meets the outline."""
    dx, dy = math.cos(t), math.sin(t)
    pts = [(p[0] - C[0], C[1] - p[1]) for p in ring]
    best = 0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        ex, ey = x1 - x0, y1 - y0
        det = ex * dy - ey * dx
        if abs(det) < 1e-9:
            continue
        s = (x0 * ey - y0 * ex) / (dx * ey - dy * ex)
        u = (x0 * dy - y0 * dx) / -det if det else 0
        u = ((dx * s - x0) * ex + (dy * s - y0) * ey) / (ex * ex + ey * ey)
        if -1e-6 <= u <= 1 + 1e-6 and s > best:
            best = s
    return best * dx, best * dy


ANGLES = [2 * math.pi * i / N for i in range(N)]
OUTER = [ray(DATA['stadium']['outer'], t) for t in ANGLES]
INNER = [ray(DATA['stadium']['holes'][0], t) for t in ANGLES]


def smooth(ring, k=2):
    """The data is on a 0.5 m grid: a light smoothing removes the kinks."""
    for _ in range(k):
        ring = [tuple((ring[i - 1][c] + 2 * ring[i][c] + ring[(i + 1) % N][c]) / 4 for c in (0, 1)) for i in range(N)]
    return ring


OUTER, INNER = smooth(OUTER), smooth(INNER)


def at(i, f, z):
    """Point at fraction f of the way from the pitch side (0) to the outside (1)."""
    a, b = INNER[i % N], OUTER[i % N]
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, z)


def band(a, f0, z0, f1, z1, mat, flip=False, first=0, last=N, **kw):
    rows = [[at(i, f0, z0) for i in range(first, last + 1)], [at(i, f1, z1) for i in range(first, last + 1)]]
    return a.grid(rows, mat, flip=flip, **kw)


TUNNEL, STAIR, DOOR = 35, 41, 36  # segments of the ring: way to the pitch, stairs to the second tier, main door


def terrace(a, f0, z0, f1, z1, rows, aisles=6, cut=()):
    """Steps with rows of seats; a stair without seats every `aisles` segments."""
    for r in range(rows):
        fa, fb = f0 + (f1 - f0) * r / rows, f0 + (f1 - f0) * (r + 1) / rows
        z = z0 + (z1 - z0) * (r + 1) / rows
        zp = z0 + (z1 - z0) * r / rows
        spans, start = [], 0
        for i, until in cut:  # (segment, up to which fraction it is open)
            if fa < until:
                spans, start = spans + [(start, i)], i + 1
        for first, last in spans + [(start, N)]:
            band(a, fa, zp, fa, z, CONCRETE, smooth=False, first=first, last=last)
            band(a, fa, z, fb, z, CONCRETE, smooth=False, first=first, last=last)
            for i in range(first, last):  # the stairs between the seats: a half step on every row
                if i % aisles == aisles - 1:
                    h, m = zp + (z - zp) / 2, fa - (fb - fa) * 0.45
                    band(a, m, zp, m, h, SEATS, smooth=False, first=i, last=i + 1)
                    band(a, m, h, fa, h, CONCRETE, smooth=False, first=i, last=i + 1)
        fs, ft = fa + (fb - fa) * 0.45, fa + (fb - fa) * 0.8
        for i in range(0, N, aisles):
            band(a, fs, z + 0.42, ft, z + 0.42, SEATS, first=i, last=i + aisles - 1, smooth=False)
            band(a, ft, z + 0.42, ft + 0.004, z + 0.85, SEATS, first=i, last=i + aisles - 1, smooth=False)


def stadium():
    a = Asset('SM_Stadio_Grande_Torino_Details', 'Landmarks', 90000)
    # glass barrier and the three rings
    for first, last in ((0, 29), (30, TUNNEL), (TUNNEL + 1, STAIR), (STAIR + 1, N)):  # open: tunnel, two stairs to the seats
        band(a, 0.0, 0, 0.0, 2.2, GLASS, smooth=False, first=first, last=last)
        band(a, 0.0, 2.2, 0.0, 2.3, STEEL, smooth=False, first=first, last=last)
    terrace(a, 0.05, 1.0, 0.36, 6.4, 11, cut=[(TUNNEL, 0.18)])
    band(a, 0.36, 6.4, 0.36, 8.2, CONCRETE, smooth=False)
    band(a, 0.36, 8.2, 0.40, 8.2, CONCRETE, smooth=False)
    terrace(a, 0.40, 8.2, 0.72, 15.4, 13, cut=[(STAIR, 0.5)])
    band(a, 0.72, 15.4, 0.72, 17.4, 'M_Paint_Red', smooth=False)
    terrace(a, 0.735, 17.0, 0.93, 21.8, 8)
    # outside (photo from piazzale Grande Torino): gates and walls under a thin canopy, a strip of glass between the
    # ribs, a red band, the leaning concrete underside of the top ring, an open gallery with a railing
    band(a, 0.93, 0, 0.93, 4.4, 'M_Paint_White', flip=True, smooth=False, last=DOOR)
    band(a, 0.93, 0, 0.93, 4.4, 'M_Paint_White', flip=True, smooth=False, first=DOOR + 1)
    band(a, 0.93, 4.4, 1.02, 4.4, CONCRETE, flip=True, smooth=False)
    band(a, 1.02, 4.4, 1.02, 4.8, CONCRETE, flip=True, smooth=False)
    band(a, 0.93, 4.8, 1.02, 4.8, CONCRETE, smooth=False)
    band(a, 0.925, 4.8, 0.925, 8.6, GLASS, flip=True, smooth=False)
    band(a, 0.925, 8.6, 0.93, 9.6, 'M_Paint_Red', flip=True, smooth=False)
    band(a, 0.93, 9.6, 1.0, 17.2, CONCRETE, flip=True, smooth=False)
    band(a, 1.0, 17.2, 1.0, 18.2, 'M_Stone_Light', flip=True, smooth=False)
    band(a, 0.95, 18.2, 1.0, 18.2, CONCRETE, smooth=False)
    band(a, 0.95, 18.2, 0.95, 21.8, CONCRETE, flip=True, smooth=False)
    for z in (18.7, 19.1, 19.45):
        a.tube([at(i, 0.995, z) for i in range(N)], 0.03, STEEL, seg=4, closed=True)
    for k in range(3 * N):  # frames of the glass strip, posts of the railing
        m = (k % 3) / 3
        for f, z0, z1, w in ((0.927, 4.8, 8.6, 0.10), (0.995, 18.2, 19.45, 0.05)):
            x0, y0, _ = at(k // 3, f, 0)
            x1, y1, _ = at(k // 3 + 1, f, 0)
            a.box((w, w, z1 - z0), (x0 + (x1 - x0) * m, y0 + (y1 - y0) * m, (z0 + z1) / 2), STEEL)
    a.tube([at(i, 0.927, 6.7) for i in range(N)], 0.05, STEEL, seg=4, closed=True)
    band(a, 0.93, 21.8, 0.95, 21.8, CONCRETE, smooth=False)
    # pillars, roof columns and trusses: one every two segments
    for i in range(0, N, 2):
        t = math.degrees(math.atan2(at(i, 1, 0)[1] - at(i, 0, 0)[1], at(i, 1, 0)[0] - at(i, 0, 0)[0]))
        # ribs under the stands: a leaning blade on every bay
        q = [at(i, 0.92, 4.8), at(i, 0.962, 4.8), at(i, 1.003, 17.0), at(i, 0.98, 17.0), at(i, 0.92, 9.6)]
        d = (-math.sin(math.radians(t)) * 0.35, math.cos(math.radians(t)) * 0.35)
        sides = [[(x + d[0] * k, y + d[1] * k, z) for x, y, z in q] for k in (-1, 1)]
        for side_, order in ((sides[0], 1), (sides[1], -1)):
            a.quad(side_[::order], CONCRETE)
        for k in range(5):
            m = (k + 1) % 5
            a.quad([sides[0][m], sides[0][k], sides[1][k], sides[1][m]], CONCRETE)
        if i % 4 == 0 and i != DOOR:  # gates of the ground floor
            p, q = at(i, 0.933, 0), at(i + 1, 0.933, 0)
            c = [(p[0] * (1 - m) + q[0] * m, p[1] * (1 - m) + q[1] * m) for m in (0.35, 0.95)]
            a.quad([(*c[0], 0), (*c[1], 0), (*c[1], 3.4), (*c[0], 3.4)], 'M_Metal_Black', both=True)
            # white mast with its cables
        if i % 4 == 0:
            top_ = at(i, 0.95, 36.0)
            for m in (-1, 1):
                x, y, z = at(i, 0.97, 21.6)
                a.tube([(x + d[0] * 5 * m, y + d[1] * 5 * m, z), top_], 0.24, SEATS, seg=8)
            for f_, z in ((0.60, 28.3), (0.36, 29.5), (1.05, 26.0)):
                a.tube([top_, at(i, f_, z)], 0.05, SEATS, seg=5)
        a.tube([at(i, 0.95, 21.6), at(i, 0.93, 26.2)], 0.28, STEEL, seg=8)
        top = [at(i, 1.03, 26.4), at(i, 0.70, 27.9), at(i, 0.36, 29.2), at(i, 0.02, 30.2)]
        low = [at(i, 0.95, 24.9), at(i, 0.70, 25.9), at(i, 0.36, 27.9), at(i, 0.04, 29.7)]
        a.tube(low, 0.16, STEEL, seg=6)
        a.tube([at(i, 0.55, 26.9), top[1]], 0.07, STEEL, seg=5)
        for k in range(3):
            a.tube([low[k], top[k + 1]], 0.08, STEEL, seg=5)
            a.tube([low[k + 1], top[k + 1]], 0.08, STEEL, seg=5)
    # roof: opaque outer part, see-through inner third, gutter, catwalk with lights
    for (f0, z0), (f1, z1), mat in (((1.05, 26.5), (0.70, 28.1), STEEL), ((0.70, 28.1), (0.36, 29.4), STEEL),
                                    ((0.36, 29.4), (0.02, 30.4), 'M_Glass_Dark')):
        band(a, f0, z0, f1, z1, mat, flip=True)
        band(a, f0, z0 - 0.12, f1, z1 - 0.12, mat)
    band(a, 1.05, 25.7, 1.05, 26.5, SEATS, flip=True, smooth=False)
    band(a, 0.02, 29.9, 0.02, 30.45, SEATS, smooth=False)
    for f in (0.12, 0.24, 0.36, 0.53, 0.70, 0.87):
        z = 26.5 + (1.05 - f) * 3.8 - 0.3
        a.tube([at(i, f, z) for i in range(N)], 0.06, STEEL, seg=4, closed=True)
    for i in range(N):
        if i % 3:
            x, y, z = at(i, 0.02, 30.85)
            t = math.degrees(math.atan2(y, x))
            a.box((0.35, 1.7, 0.55), (x, y, z), 'M_Metal_Black', rot=(0, 0, t))
            x, y, z = at(i, 0.012, 30.85)
            a.box((0.05, 1.5, 0.42), (x, y, z), 'M_Light_White', rot=(0, 0, t))
    a.tube([at(i, 0.03, 31.5) for i in range(N)], 0.035, STEEL, seg=4, closed=True)
    # pitch-side benches and goals
    p = [(q[0] - C[0], C[1] - q[1]) for q in DATA['stadium']['pitch']]
    for (x0, y0), (x1, y1), s in ((p[0], p[3], -1), (p[1], p[2], 1)):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2 + s * 0
        ux, uy = (x1 - x0) / math.hypot(x1 - x0, y1 - y0), (y1 - y0) / math.hypot(x1 - x0, y1 - y0)
        g = [(mx - ux * 3.66, my - uy * 3.66), (mx + ux * 3.66, my + uy * 3.66)]
        a.tube([(*g[0], 0), (*g[0], 2.44), (*g[1], 2.44), (*g[1], 0)], 0.06, SEATS, seg=8)
    # collision: outside wall, glass round the pitch, slopes on the two lower tiers and the gangway between them
    def hull(i, *section):
        a.collide_hull([at(k, f, z) for k in (i, i + 1) for f, z in section])
    for i in range(N):
        hull(i, *((f, z) for f in (0.925, 0.96) for z in (0 if i != DOOR else 3.4, 21)))
        if i not in (29, TUNNEL, STAIR):
            hull(i, *((f, z) for f in (-0.004, 0.004) for z in (0, 2.3)))
        g = 0.18 if i == TUNNEL else 0.05
        zg = 1.0 + (g - 0.05) * 5.4 / 0.31
        hull(i, (g, zg), (0.36, 6.4), (0.36, 6.1), (g, zg - 0.3))
        hull(i, (0.355, 6.0), (0.355, 8.2), (0.4, 6.0), (0.4, 8.2))
        g = 0.5 if i == STAIR else 0.4
        zg = 8.2 + (g - 0.4) * 7.2 / 0.32
        hull(i, (g, zg), (0.72, 15.4), (0.72, 15.1), (g, zg - 0.3))
        hull(i, (0.72, 15.1), (0.72, 17.4), (0.74, 15.1), (0.74, 17.4))
    return a


def tower():
    ring = [(p[0], p[1]) for p in DATA['maratonaTower']['outer']]
    c = centre(ring)
    h = DATA['maratonaTower']['h']
    a = Asset('SM_Torre_Maratona', 'Landmarks', 6000)
    turn = 26.5  # degrees: direction of the outline's long side (9 m east, 4.5 m south)
    r = math.radians(-turn)

    def b(w, d, z0, z1, x, y, mat, bevel=0.04):
        a.box((w, d, z1 - z0), (x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r), (z0 + z1) / 2), mat,
              rot=(0, 0, -turn), bevel=bevel)
    w, d = 9.4, 7.0  # the long side follows the outline
    b(w - 0.6, d - 0.6, 6.0, h - 0.8, 0, 0, 'M_Metal_Black')
    for x in (-1, 1):  # light corners
        for y in (-1, 1):
            b(1.5, 1.2, 6.0, h - 1.4, x * (w / 2 - 0.75), y * (d / 2 - 0.6), 'M_Stone_Light')
    b(w, d, h - 1.4, h, 0, 0, 'M_Stone_Light')
    b(w - 0.8, d - 0.8, h, h + 0.02, 0, 0, CONCRETE, bevel=0)
    for k in range(9):  # vertical ribs of the dark middle
        x = -2.9 + 5.8 * k / 8
        for y in (-1, 1):
            b(0.16, 0.3, 6.0, h - 1.4, x, y * (d / 2 - 0.35), 'M_Metal_Grey', bevel=0.02)
    for k in range(6):
        y = -1.9 + 3.8 * k / 5
        for x in (-1, 1):
            b(0.3, 0.16, 6.0, h - 1.4, x * (w / 2 - 0.35), y, 'M_Metal_Grey', bevel=0.02)
    for z in range(9, 38, 4):  # landings seen behind the ribs
        b(w - 0.5, d - 0.5, z, z + 0.25, 0, 0, 'M_Metal_Grey', bevel=0)
    b(w + 1.0, d + 1.0, 0, 6.0, 0, 0, 'M_Stone_Ashlar')
    b(w + 1.3, d + 1.3, 5.8, 6.1, 0, 0, 'M_Stone_Light')
    for y in (-1, 1):  # tall arched door on both long sides
        face = y * (d / 2 + 0.5)
        b(2.0, 0.1, 0, 3.6, 0, face, 'M_Glass_Dark', bevel=0)
        for k in range(8):
            t0 = math.pi * (k + 0.5) / 8
            b(0.42, 0.2, 3.6 + 1.0 * math.sin(t0) - 0.2, 3.6 + 1.0 * math.sin(t0) + 0.2, 1.05 * math.cos(t0), face, 'M_Stone_Light', bevel=0.02)
            b(2 * 0.95 * math.cos(math.asin((k + 0.5) / 8.5)), 0.1, 3.6 + 0.95 * k / 8, 3.6 + 0.95 * (k + 1) / 8, 0, face, 'M_Glass_Dark', bevel=0)
        for x in (-1, 1):
            b(0.3, 0.2, 0, 3.6, x * 1.12, face, 'M_Stone_Light', bevel=0.02)
        for x in (-3.4, 3.4):
            b(1.1, 0.12, 1.4, 3.4, x, face, 'M_Glass_Dark', bevel=0)
    a.collide((8.5, 8.5, h), (0, 0, h / 2))
    return a, c


def cauldron():
    """Bundle of five tubes that leave the ground together and open towards the burner."""
    h = DATA['cauldron']['h']
    a = Asset('SM_Braciere_Olimpico', 'Landmarks', 9000)
    a.cyl(3.2, 0.5, (0, 0, 0.25), CONCRETE, seg=32)
    for k in range(5):
        pts, radii = [], []
        for i in range(15):
            t = i / 14
            ang = 2 * math.pi * k / 5 + 1.15 * t
            r = 1.55 - 1.15 * math.sin(math.pi * min(1, t * 1.05)) ** 0.8 + 1.0 * t ** 3
            pts.append((r * math.cos(ang), r * math.sin(ang), 0.4 + (h - 2.0) * t))
            radii.append(0.36 - 0.18 * t)
        a.tube(pts, radii, STEEL, seg=10)
    for i in range(1, 12):
        t = i / 12
        r = 1.55 - 1.15 * math.sin(math.pi * min(1, t * 1.05)) ** 0.8 + 1.0 * t ** 3
        ring = [(r * math.cos(2 * math.pi * k / 5 + 1.15 * t), r * math.sin(2 * math.pi * k / 5 + 1.15 * t), 0.4 + (h - 2) * t)
                for k in range(5)]
        a.tube(ring, 0.05, STEEL, seg=5, closed=True)
    a.lathe([(0.3, h - 2.6), (1.1, h - 1.6), (1.75, h - 0.5), (1.8, h), (1.65, h), (0.9, h - 1.2), (0.0, h - 1.4)], (0, 0, 0), STEEL, seg=24)
    a.collide((3.6, 3.6, h), (0, 0, h / 2))
    return a


def local(p):
    """data/torino.json metres -> the city's [east, south] (origin of the export)."""
    origin = json.loads((nt.ART.parent / 'unreal' / 'import' / 'santa_rita_data.json').read_text(encoding='utf-8'))
    o = origin['coordinates']['originMapMetres']
    return [round(p[0] - o[0], 2), round(p[1] - o[1], 2)]


def main():
    nt.reset()
    import stadio_inside as inside
    s, (t, tc), c, n = stadium(), tower(), cauldron(), inside.build()
    for a in (s, n):
        print('  ', a.name, sum(len(f.verts) - 2 for f in a.bm.faces), 'triangles,', len(a.ucx), 'collision shapes')
    inside.check([s, n])
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []  # draft: small pictures, nothing written; or the views to draw
    draft = 'draft' in args
    if draft:
        s.place()
        n.place()
        inside.pictures([v for v in args if v != 'draft'], True)
        return
    for a in (s, t, c, n):
        a.export()
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    south = [0, 1]
    for asset, p in ((s, C), (t, tc), (c, DATA['cauldron']['pos'])):
        old['landmarks'][asset.name]['at'] = local(p)
        old['landmarks'][asset.name]['front'] = south
    inside.placement(old, local(C))
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')
    s.place()
    n.place()
    t.place((tc[0] - C[0], C[1] - tc[1], 0))
    q = DATA['cauldron']['pos']
    c.place((q[0] - C[0], C[1] - q[1], 0))
    g = Asset('Sample_Ground', 'none', 10 ** 6, collision=False)
    g.box((600, 600, 0.1), (0, 0, -0.06), 'M_Asphalt_Sidewalk')
    pitch = [(v[0] - C[0], C[1] - v[1], 0.03) for v in DATA['stadium']['pitch']]
    g.quad(pitch, 'M_Grass_Park')
    g.place()
    nt.studio((0, 0, 5), (150, 215, 120), 38, sun=(50, 0, 150))
    nt.render(nt.ART / 'renders' / 'A5_Stadio.jpg', (1300, 850), 16)
    nt.camera((0, 60, 22), (150, 200, 2), 30)
    nt.render(nt.ART / 'renders' / 'A5_Stadio_Street.jpg', (1300, 700), 16)
    nt.camera((0, 60, 16), (-8, -52, 9), 24)
    nt.render(nt.ART / 'renders' / 'A5_Stadio_Inside.jpg', (1300, 750), 16)
    inside.pictures([], False)
    nt.save('Stadio_Grande_Torino')
    nt.write_qa('A5_Stadio', [s, t, c, n])


if __name__ == '__main__':
    main()
