"""The gardens and the sports grounds of Santa Rita (A7).

    blender --background --python art/tools/build_open_air.py -- [place ...] [draft] [pictures] [none]
    npm run unreal; python tools/street_scene.py --layout          (afterwards)

No names: all of them, files and pictures. `draft`: small pictures, no files; `pictures`: no files; `none`: no pictures.
Sources in art/refs/Santa_Rita_Places/STUDY.md. Real, from OpenStreetMap: outlines, paths and their paving, sports and size
of every pitch, playgrounds, benches and bins it has, the pieces of the playground in the Luria garden, position and overall size
of the three sculptures by Massimo Ghiotti in the ex Baratti garden. From the aerial photo of Regione Piemonte (2010, looked at,
not copied): where the trees stand and how wide they are; it is older than the sports centre of the CRAL Reale Mutua (2019), whose trees
may differ today.
Invented: width of the paths where the map has none, species of the trees, benches and bins where the map has none, all the
lamps, the pieces of the other playgrounds (and the place of the one in the Pajetta garden), lines, goals, fences, gates and
floodlights of the pitches, the layout of the skatepark and of the bowling lanes, the huts, the sculptures' shapes (plain steel
volumes of the right size, not copies of the works), the inside of the sports hall of the CRAL Reale Mutua.
Nothing marks the tennis and basketball courts of the CRAL: the map names them but does not say where they are.
The trees, benches, bins and lamps are props in art/placements.json, not in the meshes; a garden without paths has no mesh.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401

import nt_art as nt  # noqa: E402
import places_kit as kit  # noqa: E402
from build_circolo_stampa import Frame, arc, bench, fence, flat, goal, outline, pole, span, stroke, tennis, wire  # noqa: E402
from build_piazza_armi import seesaw, swing, web  # noqa: E402
from nt_art import Asset  # noqa: E402
from rooms import House, level, room, strip  # noqa: E402
from sme_parts import bar  # noqa: E402

GREY, BLACK, GREEN, WHITE = 'M_Metal_Grey', 'M_Metal_Black', 'M_Metal_DarkGreen', 'M_Paint_White'
RED, BLUE, YELLOW, WOOD, CONCRETE = 'M_Paint_Red', 'M_Paint_Blue', 'M_GTT_Yellow', 'M_Wood_Bench', 'M_Concrete_Stadium'
PAVED = dict(paving_stones='M_Paving_Blocks', sett='M_Porphyry_Cobbles', concrete=CONCRETE, asphalt='M_Asphalt_Sidewalk', grass='M_Gravel_Park')
FLOOR = dict(soccer='M_Turf_Sport', futsal='M_Turf_Sport', basketball='M_Hard_Court_Grey', tennis='M_Hard_Court_Blue', beachvolleyball='M_Gravel_Park',
             boules='M_Gravel_Park', roller_skating=CONCRETE, asphalt='M_Hard_Court_Grey')
G = 0.1  # floor of the pitches

# playgrounds the map does not place exactly: metres east and south
PLAY_AT = dict(Pajetta=[(-396, 741)])
PLACES = {  # sports grounds: [(way of the pitch, height of the fence, floodlights)]
    'Osoppo_Pitch': [('122455822', 3.0, True)], 'Osoppo_Futsal': [('305071206', 4.0, True)], 'Osoppo_Skating': [('1126470600', 1.1, False)],
    'Osoppo_Bowls': [('1503356183', 1.1, True)], 'Reale_Mutua': [('106512428', 4.0, True), ('1172363858', 3.0, False)],
    'Santa_Rita_Pitches': [('252850307', 3.0, False), ('304926003', 3.0, False), ('304926004', 3.0, False), ('304926005', 3.0, False), ('304926006', 3.0, False)],
    'Agnelli': [('191136084', 4.0, True)], 'Caprera': [('151216651', 4.0, True)], 'Caprera_Tennis': [('860988474', 3.2, True)],
    'Madonna_Rose_Pitch': [('191379107', 4.0, True)], 'Skating_Natale_Re': [('914614317', 0, False)]}
GARDENS = [k for k, p in kit.DATA.items() if p['kind'] == 'gardens']


class Place:
    def __init__(self, name):
        self.name = name
        self.sport = name in PLACES
        self.data = kit.DATA['Caprera' if name == 'Caprera_Tennis' else name]
        ring = self.data['outline'][0]
        if self.sport:
            ring = next(b[1][:-1] for b in self.data['areas'] if b[0] == PLACES[name][0][0])
        self.f = kit.Frame(ring)
        self.ring = [self.f.xy(p) for p in ring]
        self.outline = [self.f.xy(p) for p in self.data['outline'][0]]
        self.a = Asset(('SM_Sport_' if self.sport else 'SM_Garden_') + name, 'Landmarks', 90000)
        self.full, self.paths, self.props, self.lights, self.taken, self.gates, self.pads = [], [], {}, [], [], [], []

    def solid(self, p, gap):
        return any(kit.inside(p, r) or kit.edge_dist(p, r) < gap for r in self.full) or any(kit.seg_dist(p, q, r) < w / 2 + gap for w, pts, _m in self.paths for q, r in zip(pts, pts[1:]))

    def put(self, name, p, deg, *more):
        self.props.setdefault(name, []).append([*self.f.world(*p), deg, *more])

    # ---- gardens ----
    def draw_paths(self):
        count = {}
        for _i, pts, t in self.data['paths']:
            mat = PAVED.get(t.get('surface'), 'M_Paving_Blocks' if t.get('highway') != 'path' else 'M_Gravel_Park')
            w = float(t['width']) if str(t.get('width', '')).replace('.', '').isdigit() else 2.6 if t.get('highway') != 'path' else 1.6
            fine = []
            for p, q in zip(pts, pts[1:]):
                p, q = self.f.xy(p), self.f.xy(q)
                n = max(1, int(math.dist(p, q) / 1.0))
                fine += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
            fine.append(self.f.xy(pts[-1]))
            part, cut = [], []
            for p in [*fine, None]:
                if p and (kit.inside(p, self.outline) or kit.edge_dist(p, self.outline) < 0.8):
                    part.append(p)
                elif part:
                    cut.append(part)
                    part = []
            for part in cut:
                if len(part) < 3:
                    continue
                keep = [part[0]] + [q for p, q, r in zip(part, part[1:], part[2:]) if abs((q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])) > 0.02] + [part[-1]]
                k = count[mat] = count.get(mat, 0) + 1
                kit.ribbon(self.a, keep, w, 0.05 + 0.002 * (len(self.paths) % 14), mat)
                self.paths.append((w, keep, mat))

    def playground(self, p, pieces=None):
        """Rubber floor with slide, swings, seesaw and climbing ropes, away from the paths."""
        a, size = self.a, (6.5, 5.0)

        def ring(c):
            return [(c[0] + i * size[0], c[1] + j * size[1]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

        def good(c):
            r = ring(c)
            pts = [((x0 * (4 - k) + x1 * k) / 4, (y0 * (4 - k) + y1 * k) / 4) for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1]) for k in range(4)]
            return all(kit.inside(q, self.outline) and not self.solid(q, 0.15) for q in [*pts, c])
        spots = sorted(((p[0] + i, p[1] + j) for i in range(-24, 25) for j in range(-24, 25)), key=lambda q: math.dist(p, q))
        c = next((q for q in spots if good(q)), None)
        if c is None:
            return print('   no room for a playground in', self.name)
        r = ring(c)
        flat(a, r, 0.07, 'M_Rubber_Play')
        for q, s in zip(r, r[1:] + r[:1]):
            bar(a, q, s, 0, 0.1, 0.12, WOOD)
        self.full.append(r)
        x, y = c
        swing(a, x - 3.6, y - 2.6)
        seesaw(a, x + 3.8, y - 3.0, 12)
        self.slide(x + 0.2, y + 2.2)
        if self.data['kind'] == 'gardens' and self.name in ('Luria', 'Montu', 'Compans'):
            web_at = (x - 3.4, y + 1.6)
            self.climb(*web_at)
        else:
            self.climb(x - 4.6, y + 2.4)
        for k, mat in enumerate((RED, YELLOW)):  # spring horses
            u, v = x + 4.6 + 0.2 * k, y + 0.4 + 1.9 * k
            a.cyl(0.09, 0.35, (u, v, 0.22), GREY, seg=8)
            bar(a, (u - 0.4, v), (u + 0.4, v), 0.4, 0.62, 0.2, mat, True)
            bar(a, (u + 0.25, v), (u + 0.45, v), 0.6, 0.95, 0.12, mat)
        return c

    def slide(self, x, y):
        a = self.a
        for i in (0, 1):
            for j in (-0.5, 0.5):
                a.cyl(0.05, 2.6, (x + i * 1.1, y + j, 1.3), WOOD, seg=8)
        span(a, (x - 0.05, x + 1.15), (y - 0.55, y + 0.55), (1.32, 1.4), WOOD, True)
        a.quad([(x - 0.25, y - 0.7, 2.55), (x + 1.35, y - 0.7, 2.55), (x + 1.35, y, 3.1), (x - 0.25, y, 3.1)], RED)
        a.quad([(x + 1.35, y + 0.7, 2.55), (x - 0.25, y + 0.7, 2.55), (x - 0.25, y, 3.1), (x + 1.35, y, 3.1)], RED)
        a.quad([(x + 1.15, y - 0.3, 1.4), (x + 3.1, y - 0.3, 0.32), (x + 3.1, y + 0.3, 0.32), (x + 1.15, y + 0.3, 1.4)], 'M_Paint_Silver')
        a.quad([(x + 1.15, y + 0.3, 1.36), (x + 3.1, y + 0.3, 0.28), (x + 3.1, y - 0.3, 0.28), (x + 1.15, y - 0.3, 1.36)], 'M_Paint_Silver')
        for j in (-0.32, 0.32):
            a.tube([(x + 1.15, y + j, 1.6), (x + 3.1, y + j, 0.5)], 0.03, YELLOW, seg=6)
        a.collide_hull([(x + 1.15, y - 0.3, 0.3), (x + 1.15, y + 0.3, 0.3), (x + 1.15, y - 0.3, 1.4), (x + 1.15, y + 0.3, 1.4), (x + 3.1, y - 0.3, 0.1), (x + 3.1, y + 0.3, 0.1),
                         (x + 3.1, y - 0.3, 0.32), (x + 3.1, y + 0.3, 0.32)])
        for k in range(6):
            bar(a, (x - 0.12 - 0.1 * (5 - k), y - 0.35), (x - 0.12 - 0.1 * (5 - k), y + 0.35), 0.2 + 0.22 * k, 0.24 + 0.22 * k, 0.05, WOOD)

    def climb(self, x, y):
        a = self.a
        for i in (-0.9, 0.9):
            for j in (-0.6, 0.6):
                a.cyl(0.045, 2.0, (x + i, y + j, 1.0), BLUE, seg=8)
        for j in (-0.6, 0.6):
            for k in range(5):
                a.tube([(x - 0.9, y + j, 0.35 + 0.4 * k), (x + 0.9, y + j, 0.35 + 0.4 * k)], 0.02, YELLOW, seg=5)
        for k in range(6):
            a.tube([(x - 0.9 + 0.36 * k, y - 0.6, 1.95), (x - 0.9 + 0.36 * k, y + 0.6, 1.95)], 0.02, YELLOW, seg=5)
        a.collide((1.8, 1.3, 1.9), (x, y, 0.95))

    def beside_paths(self):
        """Lamps, then benches and bins, at regular steps along the paths, clear of the benches and bins that the map has."""
        def free(p, gap):
            return kit.inside(p, self.outline) and kit.edge_dist(p, self.outline) > 0.8 and not self.solid(p, 0.15) and all(math.dist(p, q) > gap + g for q, g in self.taken)

        def look(p):
            best = min(((kit.seg_dist(p, q, r) - w / 2, q, r) for w, pts, _m in self.paths for q, r in zip(pts, pts[1:])), default=None, key=lambda k: k[0])
            if not best or best[0] > 12:
                c = [sum(q[k] for q in self.outline) / len(self.outline) for k in (0, 1)]
                return self.f.heading(c[0] - p[0], c[1] - p[1])
            q, r = best[1:]
            d = math.dist(q, r)
            u = ((r[0] - q[0]) / d, (r[1] - q[1]) / d)
            s = (p[0] - q[0]) * -u[1] + (p[1] - q[1]) * u[0]
            return self.f.heading(u[1] * (1 if s > 0 else -1), -u[0] * (1 if s > 0 else -1))
        mapped = 0
        for _i, p, t in self.data['things']:
            kind = t.get('amenity')
            if kind in ('bench', 'waste_basket'):
                p = self.f.xy(p)
                if kit.inside(p, self.outline):  # the map plants it by itself: here it only takes its place
                    self.taken.append((p, 0.8))
                    mapped += kind == 'bench'
        for name, step, gap in (('SM_Lamp_Turin_A', 24, 0.6), ('SM_Bench_Turin', 17, 0.95)):
            if name == 'SM_Bench_Turin' and mapped >= 5:
                continue
            side = 1
            lines = [(w, pts) for w, pts, _m in self.paths] or [(-3.0, self.outline + self.outline[:1])]
            for w, pts in lines:
                gone = step * 0.5
                for q, r in zip(pts, pts[1:]):
                    d = math.dist(q, r)
                    u = ((r[0] - q[0]) / (d or 1), (r[1] - q[1]) / (d or 1))
                    while gone < d:
                        for s in (side, -side):
                            o = (w / 2 + 0.6) * s
                            p = (q[0] + u[0] * gone - u[1] * o, q[1] + u[1] * gone + u[0] * o)
                            if w < 0:
                                p = (p[0] - (-u[1] * o) * 0, p[1])
                            if free(p, gap):
                                self.put(name, p, look(p))
                                self.taken.append((p, gap))
                                if name == 'SM_Bench_Turin':
                                    b = (p[0] + u[0] * 1.6, p[1] + u[1] * 1.6)
                                    if side > 0 and free(b, 0.3):
                                        self.put('SM_Bin_Street', b, look(b))
                                        self.taken.append((b, 0.4))
                                else:
                                    self.lights.append((*p, 3.7, 260, 13))
                                side = -side
                                break
                        gone += step
                    gone -= d

    def sculptures(self):
        """The three steel works by Massimo Ghiotti: position and size of the map; their shape here is only a plain volume."""
        a = self.a
        for _i, p, t in self.data['things']:
            if t.get('tourism') != 'artwork':
                continue
            x, y = self.f.xy(p)
            h, ln, w = float(t['height']), float(t['length']), float(t['width'])
            ln, w = max(ln, w), min(ln, w)
            span(a, (x - ln / 2 - 0.3, x + ln / 2 + 0.3), (y - w / 2 - 0.3, y + w / 2 + 0.3), (0, 0.15), CONCRETE, True)
            if h > 6:  # a mast with a leaning sail
                a.cyl(0.14, h, (x - ln * 0.3, y, h / 2), 'M_Paint_Maroon', seg=10)
                for k in range(4):
                    bar(a, (x - ln * 0.3, y + (k - 1.5) * 0.3), (x + ln * 0.5 - 0.35 * k, y + (k - 1.5) * 0.3), h * 0.3 + k * 0.9, h * 0.3 + k * 0.9 + 0.7, 0.05, 'M_Paint_Maroon')
            elif w < 1:  # two frames that hold each other
                for s in (-1, 1):
                    a.tube([(x + s * ln / 2, y, 0.1), (x + s * 0.2, y, h - 0.1), (x - s * 0.6, y, h * 0.45)], 0.12, 'M_Paint_Maroon', seg=8)
            else:  # the fountain: a row of bent sheets over a basin
                span(a, (x - ln / 2, x + ln / 2), (y - w / 2, y + w / 2), (0.15, 0.2), 'M_Water_Deep')
                for k in range(7):
                    u = x - ln / 2 + 0.6 + k * (ln - 1.2) / 6
                    a.tube([(u, y - w * 0.3, 0.15), (u, y - 0.1, h * 0.6), (u, y + 0.35 * math.sin(k), h - abs(k - 3) * 0.35)], 0.08, 'M_Paint_Silver', seg=8)
            a.collide((ln * 0.8, max(0.5, w * 0.6), h), (x, y, h / 2))
            self.full.append([(x - ln / 2 - 0.4, y - w / 2 - 0.4), (x + ln / 2 + 0.4, y - w / 2 - 0.4), (x + ln / 2 + 0.4, y + w / 2 + 0.4), (x - ln / 2 - 0.4, y + w / 2 + 0.4)])

    def skatepark(self, p):
        """Slab with two quarter pipes, a box with its rail and a low pyramid."""
        a, (x, y) = self.a, p
        slab = [(x - 11, y - 6), (x + 11, y - 6), (x + 11, y + 6), (x - 11, y + 6)]
        flat(a, slab, 0.09, CONCRETE)
        self.full.append(slab)
        for s in (-1, 1):
            pts = [(x + s * (10.6 - 2.4 * math.sin(t * math.pi / 14)), 0.09 + 1.5 * (1 - math.cos((7 - t) * math.pi / 14)) if t < 7 else 0.09) for t in range(8)]
            for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
                q = [(x0, y - 4, z0), (x1, y - 4, z1), (x1, y + 4, z1), (x0, y + 4, z0)]
                a.quad(q if s < 0 else q[::-1], 'M_Metal_Grey')
                a.collide_hull([(xx, yy, zz) for xx, zt in ((x0, z0), (x1, z1)) for yy in (y - 4, y + 4) for zz in (0, zt + 0.001)])
            bar(a, (x + s * 10.8, y - 4), (x + s * 10.8, y + 4), 0, 1.59, 0.4, CONCRETE, True)
            for yy in (y - 4, y + 4):
                low = [(px, yy, 0.09) for px, _z in pts]
                for (px, pz), (qx, qz), b, c in zip(pts, pts[1:], low, low[1:]):
                    q = [b, c, (qx, yy, qz), (px, yy, pz)]
                    a.quad(q, CONCRETE)
                    a.quad(q[::-1], CONCRETE)
        span(a, (x - 2, x + 2), (y - 3.4, y - 2.6), (0.09, 0.5), CONCRETE, True)
        bar(a, (x - 2, y - 2.6), (x + 2, y - 2.6), 0.46, 0.52, 0.06, GREY)
        a.tube([(x - 2.2, y + 3, 0.09), (x - 2.2, y + 3, 0.5), (x + 2.2, y + 3, 0.5), (x + 2.2, y + 3, 0.09)], 0.03, GREY, seg=8)
        a.collide((4.4, 0.08, 0.5), (x, y + 3, 0.25))
        base = [(x - 1.8, y - 1.4, 0.09), (x + 1.8, y - 1.4, 0.09), (x + 1.8, y + 1.4, 0.09), (x - 1.8, y + 1.4, 0.09)]
        top = [(x - 0.7, y - 0.6, 0.5), (x + 0.7, y - 0.6, 0.5), (x + 0.7, y + 0.6, 0.5), (x - 0.7, y + 0.6, 0.5)]
        for i in range(4):
            a.quad([base[i], base[(i + 1) % 4], top[(i + 1) % 4], top[i]], CONCRETE)
        a.quad(top, CONCRETE)
        a.collide_hull(base + top)

    # ---- pitches ----
    def pitch(self, way, h, lamps, z=G):
        a = self.a
        area = next(b for b in self.data['areas'] if b[0] == way)
        ring, sport = area[1][:-1], area[2]['sport']
        g = kit.Frame(ring)
        # the rectangle of the pitch in its own axes, then in the model's
        q = [g.xy(p) for p in ring]
        x0, x1, y0, y1 = min(p[0] for p in q), max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q)
        if way == '252850307':
            y0 += 6
        c = self.f.xy(g.world((x0 + x1) / 2, (y0 + y1) / 2))
        e = self.f.xy(g.world((x0 + x1) / 2 + 1, (y0 + y1) / 2))
        turn = math.degrees(math.atan2(e[1] - c[1], e[0] - c[0]))
        hu, hv = (x1 - x0) / 2, (y1 - y0) / 2
        if hv > hu:
            hu, hv, turn = hv, hu, turn + 90
        fr = Frame(*c, turn)
        outer = [self.f.xy(p) for p in ring]
        if sum(p[0] * r[1] - r[0] * p[1] for p, r in zip(outer, outer[1:] + outer[:1])) < 0:
            outer = outer[::-1]
        self.full.append(outer)
        self.pads.append((sport, fr, hu, hv))
        mat = FLOOR['asphalt' if sport == 'soccer' and area[2].get('surface') == 'asphalt' else sport]
        if sport == 'soccer' and area[2].get('surface') == 'grass':
            mat = 'M_Turf_Mown_Light'
        flat(a, outer, z, mat)
        a.collide_hull([(*p, zz) for p in fr.rect(-hu, hu, -hv, hv) for zz in (0, z)])
        p, z = z, z + 0.006
        {'soccer': self.football, 'futsal': self.football, 'basketball': self.basket, 'tennis': self.tennis, 'beachvolleyball': self.volley, 'boules': self.bowls,
         'roller_skating': self.skating}[sport](fr, hu, hv, z, outer)
        gate = fr.p(0 if sport != 'tennis' else hu * 0.6, -hv)
        if sport in ('soccer', 'futsal') and hu > 25:
            gate = fr.p(6, -hv)
        gate = nearest(gate, outer)
        self.gates.append(gate)
        if h > 2:
            fence(a, outer, [gate], h=h, screen=0, gap=1.8)
        elif h:
            fence(a, outer, [gate], h=h, screen=0, gap=2.4)
        if lamps:
            for u in ((-hu * 0.6, hu * 0.6) if hu > 25 else (0,)):
                for s in (-1, 1):
                    x, y = fr.p(u, s * (hv + 0.8))
                    pole(a, x, y, fr.p(u * 0.8, 0), 9.0 if hu > 12 else 6.0)
                    self.lights.append((*fr.p(u, s * hv * 0.75), 8.4 if hu > 12 else 5.6, 1900 if hu > 25 else 900, 34 if hu > 25 else 22))

    def football(self, fr, hu, hv, z, _outer):
        a = self.a
        big = hu > 40
        m = 2.0 if big else 1.0
        u, v = hu - m, hv - m
        w = 0.1 if big else 0.07
        outline(a, fr, u, v, z, w)
        stroke(a, fr, (0, -v), (0, v), z + 0.001, w)
        r = 9.15 if big else 3.0 if hu < 26 else 6.0
        arc(a, fr, (0, 0), r, 0, 2 * math.pi, z + 0.0015, w, 32)
        gw, gh = (7.32, 2.44) if big else (3.0, 2.0) if hu < 23 else (5.0, 2.1)
        for s in (-1, 1):
            goal(a, fr, s * u, s, gw, gh)
            for deep, half in (((16.5, 20.16), (5.5, 9.16)) if big else ((min(6.0, u * 0.3), min(gw / 2 + 3, v * 0.75)),)):
                stroke(a, fr, (s * (u - deep), -half), (s * (u - deep), half), z + 0.0005, w)
                for k in (-1, 1):
                    stroke(a, fr, (s * u, k * half), (s * (u - deep), k * half), z + 0.0008, w)

    def basket(self, fr, hu, hv, z, _outer):
        a = self.a
        u, v = min(14.0, hu - 0.9), min(7.5, hv - 0.6)
        outline(a, fr, u, v, z)
        stroke(a, fr, (0, -v), (0, v), z + 0.001)
        arc(a, fr, (0, 0), 1.8, 0, 2 * math.pi, z + 0.0015, n=20)
        three = min(6.75, v - 0.6)
        for s in (-1, 1):
            for k in (-1, 1):
                stroke(a, fr, (s * u, k * 2.45), (s * (u - 5.8), k * 2.45), z + 0.0008)
            stroke(a, fr, (s * (u - 5.8), -2.45), (s * (u - 5.8), 2.45), z + 0.0005)
            back = math.pi if s > 0 else 0
            arc(a, fr, (s * (u - 5.8), 0), 1.8, back - math.pi / 2, back + math.pi / 2, z + 0.0016, n=10)
            arc(a, fr, (s * (u - 1.57), 0), three, back - 1.35, back + 1.35, z + 0.002, n=22)
            x, y = fr.p(s * (u + 0.4), 0)
            a.cyl(0.07, 3.3, (x, y, 1.65), GREY, seg=10)
            a.tube([(x, y, 3.2), (*fr.p(s * (u - 1.0), 0), 3.35)], 0.045, GREY, seg=8)
            bar(a, fr.p(s * (u - 1.05), -0.9), fr.p(s * (u - 1.05), 0.9), 2.9, 3.95, 0.03, WHITE)
            c = fr.p(s * (u - 1.45), 0)
            a.tube([(c[0] + 0.225 * math.cos(k * math.pi / 8), c[1] + 0.225 * math.sin(k * math.pi / 8), 3.14) for k in range(16)], 0.011, RED, seg=6, closed=True)
            a.collide((0.24, 0.24, 3.3), (x, y, 1.65))

    def tennis(self, fr, hu, hv, z, _outer):
        if hu > 12.5:
            tennis(self.a, fr, z, chair=hv > 8.2)
        else:  # the small asphalt court of the parish: too short for a tennis court, so a mini court
            outline(self.a, fr, hu - 1, hv - 1, z)
            wire(self.a, fr.p(0, -hv + 0.6), fr.p(0, hv - 0.6), z, z + 0.85)
            bar(self.a, fr.p(0, -hv + 0.6), fr.p(0, hv - 0.6), 0, 0.92, 0.08, None, True)
            for s in (-1, 1):
                self.a.cyl(0.04, 1.0, (*fr.p(0, s * (hv - 0.6)), 0.5), GREEN, seg=8)

    def volley(self, fr, hu, hv, z, _outer):
        a = self.a
        u, v = min(8, hu - 1.5), min(4, hv - 1.5)
        outline(a, fr, u, v, z, 0.06)
        for s in (-1, 1):
            a.cyl(0.05, 2.6, (*fr.p(0, s * (v + 0.9)), 1.3), YELLOW, seg=8)
            a.collide((0.15, 0.15, 2.6), (*fr.p(0, s * (v + 0.9)), 1.3))
        wire(a, fr.p(0, -v - 0.9), fr.p(0, v + 0.9), 1.45, 2.43)
        bar(a, fr.p(0, -v - 0.9), fr.p(0, v + 0.9), 2.4, 2.46, 0.03, YELLOW)

    def bowls(self, fr, hu, hv, z, outer):
        """Lanes of 4 m with their boards, a hut at the end."""
        a = self.a
        n = int((2 * hv - 2) / 4.2)
        u = min(13.5, hu - 3.6)
        for i in range(n + 1):
            v = (i - n / 2) * 4.2
            bar(a, fr.p(-u, v), fr.p(u, v), 0, 0.3, 0.06, WOOD, True)
        for i in range(n):
            v = (i + 0.5 - n / 2) * 4.2
            for s in (-1, 1):
                bar(a, fr.p(s * u, v - 1.6), fr.p(s * u, v + 1.6), 0, 0.3, 0.06, WOOD, True)
                stroke(a, fr, (s * (u - 7), v - 2.0), (s * (u - 7), v + 2.0), z, 0.04)
        for s in (-1.2, 1.2):
            bench(a, fr, u + 1.3, s * 3, G)
        x = -hu + 1.7
        for k, (p, q) in enumerate(((fr.p(x - 1.2, -3), fr.p(x - 1.2, 3)), (fr.p(x + 1.2, -3), fr.p(x + 1.2, 3)), (fr.p(x - 1.2, -3), fr.p(x + 1.2, -3)), (fr.p(x - 1.2, 3), fr.p(x + 1.2, 3)))):
            bar(a, p, q, 0, 2.4, 0.08, GREEN if k != 1 else WOOD, True)
        bar(a, fr.p(x, -3.3), fr.p(x, 3.3), 2.4, 2.52, 3.0, 'M_Roof_Flat')

    def skating(self, fr, hu, hv, z, outer):
        a = self.a
        if len(outer) > 8:  # the round rink of the Natale Re garden: a rail with an opening
            n = len(outer)
            for i, (p, q) in enumerate(zip(outer, outer[1:] + outer[:1])):
                if i in (0, 1):
                    continue
                for h in (0.5, 0.95):
                    a.tube([(*p, h), (*q, h)], 0.025, GREEN, seg=6)
                a.cyl(0.03, 1.0, (*p, 0.5), GREEN, seg=6)
                bar(a, p, q, 0, 1.0, 0.08, None, True)
            del n
            arc(a, fr, (0, 0), min(hu, hv) - 1.2, 0, 2 * math.pi, z, 0.08, 28)
            return
        r = hv - 1.0
        for s in (-1, 1):
            stroke(a, fr, (-(hu - 1 - r), s * r), (hu - 1 - r, s * r), z, 0.08)
            arc(a, fr, (s * (hu - 1 - r), 0), r, (0 if s > 0 else math.pi) - math.pi / 2, (0 if s > 0 else math.pi) + math.pi / 2, z + 0.001, 0.08, 16)

    # ---- the sports hall of the CRAL ----
    def hall(self):
        b = self.data['buildings'][0]
        f = kit.Frame(b[1][:-1])
        a, fit = Asset('SM_Sport_Reale_Mutua_Hall', 'Landmarks', 40000), Asset('SM_Sport_Reale_Mutua_Hall_Fit', 'Landmarks', 20000, False)
        rooms = level(0.3, 3.6, strip('u', 0, 37, 0, 6.5, 'wc wc hall=6 office store'), room('hall', 0, 37, 6.5, 10), room('gym', 0, 37, 10, 54, h=9.5),
                      room('hall', 0, 37, 54, 57.5), strip('u', 0, 37, 57.5, 71, 'gym*2 lab store'))
        for r in rooms[-3:]:
            r['kind'] = {'gym': 'canteen', 'lab': 'kitchen'}.get(r['kind'], r['kind'])
        entry = next(r['r'] for r in rooms if r['kind'] == 'hall')
        h = House(a, fit, [rooms], [((entry[0] + entry[1]) / 2, 0)], 'M_Plaster_Grey', CONCRETE, BLUE, seed=9, dado='M_Paint_Sky')
        h.roof('flat', 0, 37, 0, 10, 3.9)
        h.roof('gable', 0, 37, 10, 54, 9.8, 2.6, mat='M_Metal_Grey', axis='u')
        h.roof('flat', 0, 37, 54, 71, 3.9)
        assert not h.closed_rooms(), h.closed_rooms()
        return a, fit, h, f, b


def nearest(p, ring):
    best = None
    for a, b in zip(ring, ring[1:] + ring[:1]):
        d2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        t = max(0.12, min(0.88, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / (d2 or 1)))
        q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        if best is None or math.dist(p, q) < math.dist(p, best):
            best = q
    return best


def build(name):
    s = Place(name)
    if s.sport:
        for row in PLACES[name]:
            s.pitch(*row)
        for b in s.data['buildings']:
            s.full.append([s.f.xy(p) for p in b[1][:-1]])
    else:
        s.draw_paths()
        for b in s.data['buildings']:
            s.full.append([s.f.xy(p) for p in b[1][:-1]])
        for ar in s.data['areas']:
            t = ar[2]
            if t.get('leisure') == 'pitch' or t.get('amenity') == 'parking':
                s.full.append([s.f.xy(p) for p in ar[1][:-1]])
                if t.get('sport') == 'basketball':
                    s.full.pop()
                    s.pitch(ar[0], 0, True)
        if name == 'Baratti':
            s.sculptures()
        for _i, p, t in s.data['things']:
            if t.get('sport') == 'skateboard':
                s.skatepark(s.f.xy(p))
        spots = [s.f.xy(p) for _i, p, t in s.data['things'] if t.get('leisure') == 'playground' or t.get('playground') == 'swing']
        spots += [s.f.xy(kit_mid(ar[1][:-1])) for ar in s.data['areas'] if ar[2].get('leisure') == 'playground' and not spots]
        spots += [s.f.xy(p) for p in PLAY_AT.get(name, ())]
        for p in spots:
            s.playground(p)
    if not (s.sport and name in ('Agnelli', 'Caprera_Tennis')):  # the trees of the Agnelli are with its school
        got, at = kit.trees(s.data, s.f, s.solid, seed=len(name) * 5, conifer=0.06 if not s.sport else 0, near=0 if s.sport else 2.4,
                           ring=kit.shrink([s.f.world(*p) for p in s.outline], 1.5))
        for k, v in got.items():
            s.props.setdefault(k, []).extend(v)
        s.taken += [(p, 0.9) for p in at]
    if not s.sport:
        s.beside_paths()
    return s


def kit_mid(ring):
    return [sum(p[k] for p in ring) / len(ring) for k in (0, 1)]


def grown(ring, by):
    return kit.shrink([list(p) for p in ring], by)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    draft, only, none = 'draft' in args, 'pictures' in args, 'none' in args
    names = [a for a in args if a not in ('draft', 'pictures', 'none')] or GARDENS + list(PLACES)
    rows, report = {}, []
    size, samples = ((560, 374), 6) if draft else ((1200, 800), 16)
    for name in names:
        nt.reset()
        s = build(name)
        tris = sum(len(p.verts) - 2 for p in s.a.bm.faces)
        n = {k.replace('SM_', ''): len(v) for k, v in s.props.items()}
        print('  {:20s} {} triangles, {} shapes, trees {} of {}, {}'.format(name, tris, len(s.a.ucx), sum(v for k, v in n.items() if 'Tree' in k), len(s.data['trees']),
                                                                              {k: v for k, v in n.items() if 'Tree' not in k}))
        hall = s.hall() if name == 'Reale_Mutua' else None
        at, front = [round(v, 2) for v in s.f.o], [round(v, 4) for v in s.f.front]
        ring = [s.f.world(*p) for p in s.outline] if not s.sport or name in ('Reale_Mutua',) else [s.f.world(*p) for p in s.ring]
        props = dict(instances=s.props, lights=[[*s.f.world(x, y), round(z, 2), cd, r] for x, y, z, cd, r in s.lights], keepClear=[[*s.f.world(*g), 3.5] for g in s.gates],
                     instead=kit.shrink(ring, 1.5 if not s.sport or hall else 0.5), ownTrees=True)
        if not draft and not only:
            if tris:
                s.a.need_collision = bool(s.a.ucx)  # a garden of paths only: one walks on the ground
                s.a.export()
                report.append(s.a)
            rows[s.a.name] = (dict(at=at, front=front) if tris else None, props)
            if hall:
                a, fit, h, f, b = hall
                a.export()
                fit.export()
                report += [a, fit]
                place = dict(at=[round(v, 2) for v in f.o], front=[round(v, 4) for v in f.front])
                lit = [[*f.world(x, y), round(z, 2), cd, r] for x, y, z, cd, r, _k in sorted(h.lamps, key=lambda k: k[5])[:12]]
                rows[a.name] = (dict(place, hides='Sport_Reale_Mutua_Hall', replaces=[round(v, 2) for v in kit_mid(b[1][:-1])]), dict(instances={}, lights=lit))
                rows[fit.name] = (place, None)
        s.a.place()
        if tris and not draft and not only:
            nt.save(s.a.name[3:])
        if hall and not draft and not only:
            nt.reset()
            for m in s.hall()[:2]:
                m.place()
            nt.save('Sport_Reale_Mutua_Hall')
            nt.reset()
            s = build(name)
            hall = s.hall()
            s.a.place()
        if none:
            continue
        kit.light_scene([])
        bpy.data.objects.remove(next(o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons) == 1 and o.name.startswith('Plane')))
        lawn = [(*p, 0.0) for p in s.outline]
        me = bpy.data.meshes.new('Lawn')
        me.from_pydata([(x * 1.0, y, -0.01) for x, y, _z in lawn], [], [list(range(len(lawn)))])
        grass = bpy.data.materials.new('Lawn')
        grass.diffuse_color = (0.09, 0.17, 0.04, 1)
        grass.use_nodes = True
        grass.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.09, 0.17, 0.04, 1)
        me.materials.append(grass)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new('Lawn', me))
        for k, v in s.props.items():  # stand-ins, only for the picture
            for e, so, *_r in v:
                x, y = s.f.xy((e, so))
                if 'Tree' in k:
                    q = _r[1] if len(_r) > 1 else 1
                    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=2.9 * q, location=(x, y, 5.6 * q))
                    bpy.context.object.data.materials.append(grass)
                    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.15, depth=4 * q, location=(x, y, 2 * q))
                else:
                    dz = 3.6 if 'Lamp' in k else 0.8
                    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, dz / 2))
                    bpy.context.object.scale = (0.12, 0.12, dz) if 'Lamp' in k else (0.6, 0.6, 0.5)
        look = s.outline if not s.sport or name == 'Reale_Mutua' else [p for r in s.full for p in r]
        if hall and not draft:
            pass
        x0, x1, y0, y1 = min(p[0] for p in look), max(p[0] for p in look), min(p[1] for p in look), max(p[1] for p in look)
        w = max(x1 - x0, y1 - y0)
        c = ((x0 + x1) / 2, (y0 + y1) / 2)
        nt.camera((*c, 0), (c[0] - w * 0.35, c[1] - w * 0.85, w * 0.72), 32)
        kind = 'Sport' if s.sport else 'Garden'
        nt.render(nt.ART / 'renders' / 'A7_{}_{}.jpg'.format(kind, name), size, samples)
        if hall:
            nt.reset()
            a, fit, h, f, b = s.hall()
            a.place()
            fit.place()
            kit.light_scene([r[:5] for r in h.lamps])
            nt.camera((18, -34, 2.0), (3, -13, 5.5), 18)
            nt.render(nt.ART / 'renders' / 'A7_Sport_Reale_Mutua_Hall.jpg', size, samples)
    if rows:
        kit.write(rows)
        if len(names) == len(GARDENS) + len(PLACES):
            nt.write_qa('A7_Open_Air', report)


if __name__ == '__main__':
    main()
