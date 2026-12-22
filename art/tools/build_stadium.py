"""Stadio Olimpico Grande Torino, Torre Maratona and the 2006 Olympic cauldron (A5).

    blender --background --python art/tools/build_stadium.py      (or plain Python with bpy)

Real data: outer and inner outlines of the stands, the pitch, the tower's outline and height (40 m), the cauldron's
position and height (57 m) from OpenStreetMap (data/torino.json, landmarks). From the photos looked at (Wikimedia
Commons, "StadioGrandeTorinoCurvaPrimavera", "Stadio Olimpico di Torino"): a continuous roof on steel trusses with the
inner third see-through, three rings of stands, white seats, glass barrier around the pitch, floodlights on the inner
edge, the cauldron as a bundle of leaning tubes.
Invented details: every height of the stands and of the roof, the outside front of the stadium (concrete pillars and
glass, after its 1933 rationalist building), the shape of the tower (two tall blades joined by landings), stairs.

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


def terrace(a, f0, z0, f1, z1, rows, aisles=6):
    """Steps with rows of seats; a stair without seats every `aisles` segments."""
    for r in range(rows):
        fa, fb = f0 + (f1 - f0) * r / rows, f0 + (f1 - f0) * (r + 1) / rows
        z = z0 + (z1 - z0) * (r + 1) / rows
        zp = z0 + (z1 - z0) * r / rows
        band(a, fa, zp, fa, z, CONCRETE, smooth=False)
        band(a, fa, z, fb, z, CONCRETE, smooth=False)
        fs, ft = fa + (fb - fa) * 0.45, fa + (fb - fa) * 0.8
        for i in range(0, N, aisles):
            band(a, fs, z + 0.42, ft, z + 0.42, SEATS, first=i, last=i + aisles - 1, smooth=False)
            band(a, ft, z + 0.42, ft + 0.004, z + 0.85, SEATS, first=i, last=i + aisles - 1, smooth=False)


def stadium():
    a = Asset('SM_Stadio_Grande_Torino_Details', 'Landmarks', 90000)
    # glass barrier and the three rings
    band(a, 0.0, 0, 0.0, 2.2, GLASS, smooth=False)
    band(a, 0.0, 2.2, 0.0, 2.3, STEEL, smooth=False)
    terrace(a, 0.05, 1.0, 0.36, 6.4, 11)
    band(a, 0.36, 6.4, 0.36, 8.2, CONCRETE, smooth=False)
    band(a, 0.36, 8.2, 0.40, 8.2, CONCRETE, smooth=False)
    terrace(a, 0.40, 8.2, 0.72, 15.4, 13)
    band(a, 0.72, 15.4, 0.72, 17.4, 'M_Paint_Red', smooth=False)
    terrace(a, 0.735, 17.0, 0.93, 21.8, 8)
    # outside front: base, glazed strip, concrete ring, open gallery under the roof
    band(a, 1.0, 0, 1.0, 1.1, 'M_Luserna_Stone', flip=True, smooth=False)
    band(a, 1.0, 1.1, 1.0, 5.2, CONCRETE, flip=True, smooth=False)
    band(a, 0.99, 5.2, 0.99, 8.0, GLASS, flip=True, smooth=False)
    band(a, 1.0, 8.0, 1.0, 9.4, CONCRETE, flip=True, smooth=False)
    band(a, 0.985, 9.4, 0.985, 14.6, GLASS, flip=True, smooth=False)
    band(a, 1.0, 14.6, 1.0, 16.0, CONCRETE, flip=True, smooth=False)
    band(a, 0.985, 16.0, 0.985, 21.8, CONCRETE, flip=True, smooth=False)
    for z in (5.2, 8.0, 9.4, 14.6, 16.0):
        band(a, 0.985, z, 1.0, z, CONCRETE, flip=z in (5.2, 9.4), smooth=False)
    band(a, 0.93, 21.8, 0.985, 21.8, CONCRETE, smooth=False)
    # pillars, roof columns and trusses: one every two segments
    for i in range(0, N, 2):
        t = math.degrees(math.atan2(at(i, 1, 0)[1] - at(i, 0, 0)[1], at(i, 1, 0)[0] - at(i, 0, 0)[0]))
        x, y, _ = at(i, 1.004, 0)
        a.box((0.9, 0.55, 21.8), (x, y, 10.9), CONCRETE, rot=(0, 0, t), bevel=0.05)
        if i % 4 == 0:  # doors between the pillars
            p, q = at(i, 1.002, 0), at(i + 1, 1.002, 0)
            a.quad([(p[0] * .6 + q[0] * .4, p[1] * .6 + q[1] * .4, 0), (q[0], q[1], 0), (q[0], q[1], 3.2),
                    (p[0] * .6 + q[0] * .4, p[1] * .6 + q[1] * .4, 3.2)], 'M_Metal_Black', both=True)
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
    for i in range(0, N, 3):  # collision: boxes along the outside wall
        x, y, _ = at(i, 0.72, 0)
        length = math.dist(at(i, 0.44, 0), at(i, 1.0, 0))
        a.collide((length if abs(x) > abs(y) else 9, 9 if abs(x) > abs(y) else length, 14), (x, y, 7))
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
    b(10.2, 7.6, 0, 4.2, 0, 0, 'M_Stone_Ashlar')
    b(10.8, 8.2, 4.2, 4.6, 0, 0, CONCRETE)
    for s in (-1, 1):
        b(1.1, 5.4, 4.6, h, s * 2.5, 0, CONCRETE)
        b(0.25, 5.9, 4.6, h - 0.6, s * 2.5, 0, 'M_Stone_Light')
    b(3.9, 0.35, 4.6, h - 3, 0, 1.6, CONCRETE)
    for k in range(9):
        z = 8.2 + 3.55 * k
        b(4.2, 4.6, z, z + 0.28, 0, 0, CONCRETE)
        b(3.9, 0.05, z + 1.0, z + 1.06, 0, -2.25, STEEL, bevel=0)
        b(3.9, 0.05, z + 0.55, z + 0.6, 0, -2.25, STEEL, bevel=0)
    b(7.4, 6.4, h - 0.6, h, 0, 0, CONCRETE)
    b(1.6, 0.12, 0, 2.5, 0, -3.84, 'M_Metal_Black', bevel=0)
    for x in (-3.4, 3.4):
        b(1.8, 0.12, 1.2, 3.1, x, -3.84, GLASS, bevel=0)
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
    s, (t, tc), c = stadium(), tower(), cauldron()
    for a in (s, t, c):
        a.export()
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    south = [0, 1]
    for asset, p in ((s, C), (t, tc), (c, DATA['cauldron']['pos'])):
        old['landmarks'][asset.name]['at'] = local(p)
        old['landmarks'][asset.name]['front'] = south
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')
    s.place()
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
    nt.save('Stadio_Grande_Torino')
    nt.write_qa('A5_Stadio', [s, t, c])


if __name__ == '__main__':
    main()
