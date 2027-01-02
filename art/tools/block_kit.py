"""Blocks of flats from a list of bays: what the scripts of single blocks have in common, driven by data.

A block is its OpenStreetMap outline, a number of floors and, for each side, the bays from left to right as seen from
outside: [(kind, width), ...], with a wall material and a dict of style keys for that bay alone if needed. The widths are measured by eye, so they are scaled to fit the real length of the side.

Kinds of bay:
    W, WW, N     one window, two windows, one narrow window in the brick
    P            plain wall
    B, BB, BWB   balcony in front of a shallow loggia; two with a divider; two with a windowed pier between them
    L            deep loggia between piers, with a parapet flush with the wall
    S            brick pier with two tall strips of shutters
    C            plain shaft that stands out of the wall; CW: with a small window on each floor
    D            dark recess of the stairs with a slit window
    T            glazed strip of the stairs, with a pale grid
    G            gallery: a balcony in front of the plain wall that goes on around the corner of the block
    V            ribbon window as wide as the bay, above a parapet
    H            large opening of the stairs, closed by upright slats (style `slats`)

Style `kept`: the model has no ground floor and stands on the generated one, which keeps its shops (`keepsGround` in
art/placements.json); `first` must then be 4 m, the ground floor of the exporter.
Style `attic`: a set-back top floor behind a terrace, under the hipped roof: dict(inset, high, wall, outline if simpler).
Style `rows`: {bearing: {floor above the ground floor, from 0: bays}}, where a floor differs from the others of its side.
Style `strip`: material of the wall between the windows of a bay W.
Style `gables`: bearings of the sides shared with a neighbour or ending in a plain gable: there the roof has no slope and no eaves;
(bearing, length) where another side looks the same way.
Style `shutter`: material of the roller shutters.
Style `roofline`: a simpler outline for the roof, where the real one has a notch too small for its slopes.
Style `part`: the model is a second piece of a building that another model already replaces (no `hides` in its row).
Style `sill`, `head`: bottom and top of the windows above the floor. `shutter` may be a list: each window takes one.
Style `grid`: material of raised strips that frame the brick around each window (dict or name; `grid_side`, `grid_high` widths).
Ground floor `raised`: the same bays as above, over a base with cellar slits as high as `first` minus one storey.
`twins`: outlines of buildings with the same shape: the model stands for them too (`copies`, see twins.py).
Style `rest`: what the sides not listed are, as a function of their length.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402, F401 (first: it makes bmesh importable)
from mathutils.geometry import tessellate_polygon  # noqa: E402

from build_block_orbassano_gorizia import Wall, sheet  # noqa: E402
from build_san_marino_11 import face  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402
from twins import copy_of  # noqa: E402

GLASS, SHUTTER, DARK, CONCRETE = 'M_Glass_Dark', 'M_Paint_White', 'M_Panel_Dark', 'M_Concrete_Stadium'
STONE, WHITE, GREY = 'M_Luserna_Stone', 'M_Plaster_White', 'M_Metal_Grey'
SEEN_DOWN = (1, 1, 1, 0.75, 0.5, 0.35, 0.2, 0.0, 0.0)


def offset(ring, d):
    """A counter-clockwise ring moved outwards by d (inwards when negative), corners kept sharp; d may be one value per side."""
    out = []
    if isinstance(d, list):
        for i, p in enumerate(ring):
            (x0, y0), (x1, y1) = [((q[1] - o[1]) / math.dist(o, q), (o[0] - q[0]) / math.dist(o, q)) for o, q in ((ring[i - 1], p), (p, ring[(i + 1) % len(ring)]))]
            d0, d1, det = d[i - 1], d[i], x0 * y1 - y0 * x1
            out.append((p[0] + (d0 * y1 - d1 * y0) / det, p[1] + (x0 * d1 - x1 * d0) / det))
        return out
    for i, p in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]
        n = [((q[1] - o[1]) / math.dist(o, q), (o[0] - q[0]) / math.dist(o, q)) for o, q in ((a, p), (p, b))]
        k = d / (1 + n[0][0] * n[1][0] + n[0][1] * n[1][1])
        out.append((p[0] + (n[0][0] + n[1][0]) * k, p[1] + (n[0][1] + n[1][1]) * k))
    return out


class Block:
    def __init__(self, name, outline, front, floors, style, sides, budget=150000, twins=()):
        """front: compass bearing that the model's front faces; sides: {(bearing, length): bays} or a function."""
        self.a = Asset(name, 'Landmarks', budget)
        self.name, self.floors, self.s, self.sides = name, floors, style, sides
        self.rnd, self.twins = random.Random(name), twins
        b = math.radians(front)
        self.front = (math.sin(b), -math.cos(b))  # [east, south]
        self.along = (self.front[1], -self.front[0])
        pts = [outline[i] for i in range(len(outline)) if not straight(outline[i - 1], outline[i], outline[(i + 1) % len(outline)])]
        self.at = tuple(round((min(p[k] for p in pts) + max(p[k] for p in pts)) / 2, 2) for k in (0, 1))
        self.ring = [self.local(p) for p in pts]
        if area(self.ring) < 0:
            self.ring.reverse()
        self.first, self.storey = style.get('first', 3.4), style.get('storey', 3.0)
        self.top = self.first + self.storey * (floors - 1)

    def local(self, p):
        d = (p[0] - self.at[0], p[1] - self.at[1])
        return d[0] * self.along[0] + d[1] * self.along[1], -(d[0] * self.front[0] + d[1] * self.front[1])

    def bearing(self, w):
        e = w.n[0] * self.along[0] - w.n[1] * self.front[0]
        s = w.n[0] * self.along[1] - w.n[1] * self.front[1]
        return math.degrees(math.atan2(e, -s)) % 360

    def build(self):
        edges = [Wall(p, q) for p, q in zip(self.ring, self.ring[1:] + self.ring[:1])]
        left = dict(self.sides) if isinstance(self.sides, dict) else None
        for w, before, after in zip(edges, edges[-1:] + edges[:-1], edges[1:] + edges[:1]):
            w.n = (w.t[1], -w.t[0])
            w.turns = [math.atan2(p.t[0] * q.t[1] - p.t[1] * q.t[0], p.t[0] * q.t[0] + p.t[1] * q.t[1]) for p, q in ((before, w), (w, after))]
            b = self.bearing(w)
            if left is None:
                ground, bays = self.sides(b, w.size)
            else:
                key = min(left, key=lambda k: abs((k[0] - b + 180) % 360 - 180) + abs(k[1] - w.size), default=(999, 0))
                fits = abs((key[0] - b + 180) % 360 - 180) < 4 and abs(key[1] - w.size) < 2
                assert fits or 'rest' in self.s, (self.name, round(b), round(w.size, 1), key)
                ground, bays = left.pop(key) if fits else self.s['rest'](w.size)
            self.side(w, ground, bays)
        assert not left, (self.name, 'sides not used', left)
        self.roof()
        self.collision()
        return self.a

    # ---- one side ----
    def side(self, w, ground, bays):
        rows = self.spread(w, bays)
        special = self.near(self.s.get('rows', {}), w, {})
        for i in range(-1 if ground == 'raised' else 0, self.floors - 1):
            z = self.first + self.storey * i
            for kind, u0, u1, *more in self.spread(w, special[i]) if i in special else rows:
                usual = self.s
                self.s = dict(usual, **({'wall': more[0]} if more and more[0] else {}), **(more[1] if len(more) > 1 else {}))
                self.bay(w, kind, u0, u1, z, z + self.storey, i)
                self.s = usual
        if not self.s.get('kept'):
            self.ground(w, ground, rows)

    def near(self, table, w, default):
        """The entry of a table by bearing that fits this side, 3 degrees either way."""
        return next((v for k, v in table.items() if abs((k - self.bearing(w) + 180) % 360 - 180) < 3), default)

    def spread(self, w, bays):
        """The bays as (kind, from, to, ...) along the wall, stretched to fill it."""
        k, u, rows = w.size / sum(b[1] for b in bays), 0.0, []
        for kind, width, *more in bays:
            rows.append((kind, u, u + width * k, *more))
            u += width * k
        return rows

    def down(self):
        return self.rnd.choice(SEEN_DOWN)

    def holes(self, w, u0, u1, z0, z1, holes, mat):
        w.wall(self.a, u0, u1, z0, z1, [h[:4] for h in holes], mat)
        for h in holes:
            tone = self.s.get('shutter')
            w.window(self.a, *h, mat=mat, shutter=self.rnd.choice(tone) if isinstance(tone, (list, tuple)) else tone)

    def bay(self, w, kind, u0, u1, z, top, i):
        a, s, m = self.a, self.s, (u0 + u1) / 2
        brick, width = s['wall'], u1 - u0
        if kind in ('W', 'WW', 'N', 'P'):
            half, lo, hi = (0.4, 1.0, 2.2) if kind == 'N' else (s.get('window', 1.5) / 2, s.get('sill', 0.95), s.get('head', 2.35))
            half = min(half, width / 2 - 0.15)
            centres = {'P': (), 'WW': (u0 + width * 0.25, u0 + width * 0.75)}.get(kind, (m,))
            self.holes(w, u0, u1, z, top, [(c - half, c + half, z + lo, z + hi, self.down(), False) for c in centres], brick)
            if s.get('strip'):
                w.at(-0.02).wall(a, u0, u1, z + lo, z + hi, [(c - half, c + half, z + lo, z + hi) for c in centres], s['strip'])
            if s.get('grid'):
                side, high = s.get('grid_side', 0.25), s.get('grid_high', 0.75)
                w.box(a, (u0, u1), (z - high * 0.45, z + high * 0.55), (0, 0.05), s['grid'])
                for c0, c1 in ((u0, u0 + side), (u1 - side, u1)):
                    w.box(a, (c0, c1), (z + high * 0.55, top - high * 0.45), (0, 0.05), s['grid'])
            if s.get('band'):
                w.box(a, (u0, u1), (z - 0.14, z + 0.12), (0, 0.05), s['band'])
        elif kind == 'S':
            w.rect(a, u0, u1, z, top, brick)
            for c in (m - width * 0.17, m + width * 0.17):
                half, down = min(0.5, width * 0.11), self.rnd.choice((1, 1, 1, 0.6, 0.3))
                w.rect(a, c - half, c + half, z + 0.15, top - 0.12, GLASS, 0.02)
                w.box(a, (c - half, c + half), (top - 0.12 - 2.73 * down, top - 0.12), (0, 0.06), SHUTTER)
            w.box(a, (u0, u1), (z - 0.1, z + 0.1), (0, 0.07), WHITE)
        elif kind in ('C', 'CW'):
            d, mat = s.get('shaft_depth', 0.5), s.get('shaft', CONCRETE)
            v = w.at(-d)
            hole = [(m - 0.35, m + 0.35, z + 1.0, z + 2.1, self.rnd.choice((0, 0, 0.5)), False)] if kind == 'CW' else []
            self.holes(v, u0, u1, z, top, hole, mat)
            for u, side in ((u0, -1), (u1, 1)):
                w.jamb(a, u, z, top, 0, d, side, mat)
        elif kind == 'D':
            d = 0.9
            self.pocket(w, u0, u1, z, top, d, brick, brick)
            w.rect(a, m - 0.28, m + 0.28, z + 0.6, z + 1.9, GLASS, -d + 0.03)
        elif kind == 'T':
            d = 0.35
            self.pocket(w, u0, u1, z, top, d, brick, GLASS)
            for lo in (z - 0.08, z + self.storey * 0.48):
                w.box(a, (u0, u1), (lo, lo + 0.14), (-d, -0.12), WHITE)
            w.box(a, (m - 0.06, m + 0.06), (z, top), (-d, -0.14), WHITE)
        elif kind == 'H':
            half = min(1.05, width / 2 - 0.15)
            self.holes(w, u0, u1, z, top, [(m - half, m + half, z + 0.35, z + 2.35, 0.0, False)], brick)
            for j in range(5):
                c = m + half * (j - 2) * 0.42
                w.box(a, (c - 0.07, c + 0.07), (z + 0.35, z + 2.35), (-0.1, -0.04), s.get('slats', 'M_Wood_Bench'))
        elif kind == 'V':
            n = max(1, round(width / 1.3))
            self.holes(w, u0, u1, z, top, [(u0 + 0.06, u1 - 0.06, z + 1.0, z + 2.45, 0.0, False)], brick)
            for j in range(1, n):
                c = u0 + width * j / n
                w.box(a, (c - 0.035, c + 0.035), (z + 1.0, z + 2.45), (-0.16, -0.06), s.get('frame', GREY))
        elif kind == 'G':
            self.gallery(w, u0, u1, z, top)
        else:
            self.balcony(w, kind, u0, u1, z, top, i)

    def gallery(self, w, u0, u1, z, top):
        a, s, width = self.a, self.s, u1 - u0
        n = max(1, round(width / 2.0))
        holes = []
        for j in range(n):
            c, door = u0 + width * (j + 0.5) / n, j % 2 == 0
            half = min(0.5 if door else 0.65, width / n / 2 - 0.12)
            holes.append((c - half, c + half, z + (0.05 if door else 0.95), z + 2.3, self.down(), door))
        self.holes(w, u0, u1, z, top, holes, s['wall'])
        out = s.get('out', 1.0)
        on = [u0 < 0.01 and w.turns[0] > 0.1, u1 > w.size - 0.01 and w.turns[1] > 0.1]  # it goes on around the corner
        e0, e1 = (u0 - out * math.tan(w.turns[0] / 2) if on[0] else u0), (u1 + out * math.tan(w.turns[1] / 2) if on[1] else u1)
        pts = [(u0, 0), (u1, 0), (e1, out), (e0, out)]
        slab = s.get('slab', CONCRETE)
        w.level(a, pts, z, slab, True)
        w.level(a, pts, z - 0.18, slab, False)
        w.rect(a, e0, e1, z - 0.18, z, slab, out)
        self.rail(w.xy(e0, out - 0.04), w.xy(e1, out - 0.04), z)
        for u, side, more in ((u0, -1, on[0]), (u1, 1, on[1])):
            if not more:
                w.jamb(a, u, z - 0.18, z, 0, out, side, slab)
                self.rail(*((w.xy(u, 0), w.xy(u, out - 0.04)) if side < 0 else (w.xy(u, out - 0.04), w.xy(u, 0))), z)

    def pocket(self, w, u0, u1, z, top, d, side, back):
        """A recess d deep: its two sides and its bottom."""
        w.jamb(self.a, u0, z, top, -d, 0, 1, side)
        w.jamb(self.a, u1, z, top, -d, 0, -1, side)
        if back:
            w.rect(self.a, u0, u1, z, top, back, -d)

    def balcony(self, w, kind, u0, u1, z, top, i):
        a, s, width = self.a, self.s, u1 - u0
        deep, out = (1.5, 0.0) if kind == 'L' else (s.get('deep', 0.8), s.get('out', 1.0))
        slab = s.get('slab', CONCRETE)
        inner = w.at(deep)
        pier = [(u0 + width * 0.37, u0 + width * 0.63)] if kind == 'BWB' else []
        parts = [(u0, pier[0][0]), (pier[0][1], u1)] if pier else [(u0, u1)]
        for p0, p1 in parts:
            self.pocket(w, p0, p1, z, top, deep, s['wall'], None)
            n = max(1, round((p1 - p0) / 2.6))
            holes = []
            for j in range(n):
                c, door = p0 + (p1 - p0) * (j + 0.5) / n, j % 2 == 0
                half = min(0.55 if door else 0.7, (p1 - p0) / n / 2 - 0.1)
                holes.append((c - half, c + half, z + (0.05 if door else 0.95), z + 2.3, self.down(), door))
            self.holes(inner, p0, p1, z, top, holes, s['wall'])
            w.level(a, [(p0, 0), (p1, 0), (p1, -deep), (p0, -deep)], z, CONCRETE, True)
            w.level(a, [(p0, 0), (p1, 0), (p1, -deep), (p0, -deep)], top - 0.2, WHITE, False)
        for p0, p1 in pier:
            self.bay(w, 'W', p0, p1, z, top, i)
        w.box(a, (u0, u1), (z - 0.2, z), (0.0, max(out, 0.06)), slab)
        for c in ([(u0 + u1) / 2] if kind == 'BB' else []):
            w.box(a, (c - 0.04, c + 0.04), (z, top - 0.2), (-deep, out - 0.05), WHITE)
        e = out - 0.05 if out else 0.0
        corners = [(u0 + 0.03, 0.0), (u0 + 0.03, e), (u1 - 0.03, e), (u1 - 0.03, 0.0)] if out else [(u0, e), (u1, e)]
        for p, q in zip(corners, corners[1:]):
            self.rail(w.xy(*p), w.xy(*q), z)
        cloth = s.get('awning')
        if cloth and self.rnd.random() < s.get('awnings', 0.2):
            drop = self.rnd.choice((0.35, 0.5, 1.3))
            lo, hi, d = top - 0.25 - drop, top - 0.25, (out or 0.3) + 0.15
            sheet(a, [w.p(u0 + 0.1, lo, d), w.p(u1 - 0.1, lo, d), w.p(u1 - 0.1, hi, 0.05), w.p(u0 + 0.1, hi, 0.05)], cloth)

    def rail(self, p, q, z):
        """Railing from p to q. style rail: bars, panels (framed squares) or solid."""
        a, size = self.a, math.dist(p, q)
        mat, kind = self.s.get('rail_mat', GREY), self.s.get('rail', 'bars')
        v = Wall(p, q)
        v.n = (v.t[1], -v.t[0])
        if size < 0.1:
            return
        if kind == 'solid':
            v.box(a, (0, size), (z, z + 0.75), (-0.05, 0.05), mat)
            v.box(a, (0, size), (z + 0.95, z + 1.02), (-0.03, 0.03), GREY)
            return
        v.box(a, (0, size), (z + 0.98, z + 1.04), (-0.03, 0.03), mat)
        v.box(a, (0, size), (z + 0.08, z + 0.13), (-0.02, 0.02), mat)
        if kind == 'panels':
            n = max(1, round(size / 1.15))
            for j in range(n):
                v.box(a, (size * j / n + 0.05, size * (j + 1) / n - 0.05), (z + 0.15, z + 0.95), (-0.02, 0.02), self.s.get('panel', SHUTTER))
            return
        step = self.s.get('step', 0.17)
        n = max(1, round(size / step))
        for j in range(n + 1):
            x, y = v.xy(size * j / n)
            a.cyl(self.s.get('bar', 0.014), 0.9, (x, y, z + 0.55), mat, seg=3, cap=False)

    # ---- ground floor ----
    def ground(self, w, kind, rows):
        a, s, size, h = self.a, self.s, w.size, self.first
        base = s.get('base', STONE)
        if kind == 'open':  # raised on pillars: the wall stands 2.2 m behind
            d = s['open']
            inner = w.at(d)
            self.holes(inner, d, size - d, 0, h, [(u - 0.6, u + 0.6, 0.03, 2.4, 0.0, True) for u in frange(4, size - 4, 9)], WHITE)  # square corners
            w.level(a, [(0, 0), (size, 0), (size - d, -d), (d, -d)], h, WHITE, False)
            w.box(a, (0, size), (h - 0.35, h), (-0.35, 0.03), CONCRETE)
            for u in sorted({0.3, size - 0.3, *[r[1] for r in rows[1:]]}):
                w.box(a, (max(0.0, u - 0.25), min(size, u + 0.25)), (0, h - 0.35), (-0.5, 0.0), base)
            return
        if kind == 'raised':
            h -= self.storey
            slits = [((u0 + u1) / 2 - 0.9, (u0 + u1) / 2 + 0.9, h - 0.75, h - 0.35, 0.0, False) for k, u0, u1, *_ in rows if k == 'W' and u1 - u0 > 2.4]
            self.holes(w, 0, size, 0, h, slits, base)
            return
        holes, u = [], 0.0
        for _k, u0, u1, *_mat in rows:
            n = max(1, round((u1 - u0) / 3.4))
            for j in range(n):
                c, step = u0 + (u1 - u0) * (j + 0.5) / n, (u1 - u0) / n
                if kind == 'shops' and step > 2.2:
                    holes.append((c - step / 2 + 0.3, c + step / 2 - 0.3, 0.25, h - 0.75, self.rnd.choice((0, 0, 0, 1)) if s.get('shut', True) else 0, False))
                elif kind == 'flats' and step > 1.6:
                    half = min(0.6, step / 2 - 0.3)
                    holes.append((c - half, c + half, 1.3, 2.5, self.down(), False))
                elif kind == 'garages' and step > 2.6:
                    holes.append((c - 1.2, c + 1.2, 0.03, 2.4, self.rnd.choice(s['gates']) if 'gates' in s else 1, False))
        doors = [(size * f - 0.8, size * f + 0.8) for f in self.near(s.get('doors', {}), w, ())]
        holes = [o for o in holes if not any(o[0] < d1 + 0.2 and o[1] > d0 - 0.2 for d0, d1 in doors)]
        holes += [(d0, d1, 0.03, 2.5, 0.0, True) for d0, d1 in doors]
        self.holes(w, 0, size, 0, h, holes, base)
        w.box(a, (0, size), (h - 0.3, h), (0, 0.06), s.get('belt', CONCRETE))

    # ---- roof ----
    def roof(self):
        a, s, z, ring = self.a, self.s, self.top, self.ring
        if s.get('kept'):
            flat(a, ring, self.first, CONCRETE, False)
        if s.get('attic'):
            z, ring = self.attic(s['attic'])
        if s.get('roofline'):
            ring = [self.local(p) for p in s['roofline']]
            ring = ring[::-1] if area(ring) < 0 else ring
        over, ends = s.get('over', 1.0), []
        for p, q in zip(ring, ring[1:] + ring[:1]):
            w = Wall(p, q)
            w.n = (w.t[1], -w.t[0])
            ends.append(any(self.near({g[0]: True}, w, False) and abs(g[1] - w.size) < 0.3 if isinstance(g, tuple) else self.near({g: True}, w, False) for g in s.get('gables', ())))
        eaves = offset(ring, [0.0 if e else over for e in ends] if any(ends) else over)
        for p, q in zip(eaves, eaves[1:] + eaves[:1]):
            a.quad([(*p, z), (*q, z), (*q, z + 0.3), (*p, z + 0.3)], s.get('eaves', CONCRETE))
        flat(a, eaves, z, CONCRETE, False)
        if s['roof'] == 'flat':
            flat(a, eaves, z + 0.3, 'M_Roof_Flat', True)
            high = s.get('parapet', 0.9)
            for p, q in zip(eaves, eaves[1:] + eaves[:1]):
                v = Wall(p, q)
                v.n = (v.t[1], -v.t[0])
                v.box(a, (0, v.size), (z + 0.3, z + 0.3 + high), (-0.15, 0.0), CONCRETE)
                n = int(v.size / 0.9) if s.get('portholes', True) else 0  # the row of round holes, as dark octagons
                for j in range(n):
                    c = (j + 0.5) * v.size / n
                    v.poly(a, [(c + 0.16 * math.cos(t * math.pi / 4), z + 0.78 + 0.16 * math.sin(t * math.pi / 4), 0.012) for t in range(8)], DARK)
        else:
            inset, rise = s['inset'], s['rise']
            ridge = offset(ring, [0.0 if e else -inset for e in ends] if any(ends) else -inset)
            for i, p in enumerate(eaves):
                j = (i + 1) % len(eaves)
                q, r, t = eaves[j], ridge[j], ridge[i]
                size = math.dist(p, q)
                x = [((v[0] - p[0]) * (q[0] - p[0]) + (v[1] - p[1]) * (q[1] - p[1])) / size for v in (p, q, r, t)]
                long = math.hypot(inset + over, rise)
                a.quad([(*p, z + 0.3), (*q, z + 0.3), (*r, z + 0.3 + rise), (*t, z + 0.3 + rise)], s.get('end', s['wall']) if ends[i] else s['roof'],
                       uvs=[(x[0], 0), (x[1], 0), (x[2], long), (x[3], long)])
            flat(a, ridge, z + 0.3 + rise, s['roof'], True)
        for bearing, fraction, width, depth, back, high, mat in s.get('boxes', ()):  # tops of the stairs and lifts
            w = min((Wall(p, q) for p, q in zip(self.ring, self.ring[1:] + self.ring[:1])), key=lambda v: self.miss(v, bearing))
            w.n = (w.t[1], -w.t[0])
            u = w.size * fraction
            w.box(a, (u - width / 2, u + width / 2), (z + 0.3, z + high), (-back - depth, -back), mat)
            w.box(a, (u - width / 2 - 0.2, u + width / 2 + 0.2), (z + high, z + high + 0.14), (-back - depth - 0.2, -back + 0.2), CONCRETE)

    def attic(self, t):
        """The terrace with its parapet and the set-back floor; returns where the roof starts and its ring."""
        a, s, z = self.a, self.s, self.top
        out = offset(self.ring, t.get('ledge', 0.3))
        for ring, lo, hi, mat in ((out, z, z + 0.25, s.get('eaves', CONCRETE)),):
            for p, q in zip(ring, ring[1:] + ring[:1]):
                a.quad([(*p, lo), (*q, lo), (*q, hi), (*p, hi)], mat)
        flat(a, out, z, CONCRETE, False)
        flat(a, out, z + 0.25, 'M_Roof_Flat', True)
        edge = offset(self.ring, t.get('ledge', 0.3) - 0.1)
        for p, q in zip(edge, edge[1:] + edge[:1]):
            self.rail(p, q, z + 0.2)
        core = [self.local(p) for p in t['outline']] if 'outline' in t else self.ring
        if area(core) < 0:
            core = core[::-1]
        core, high = offset(core, -t['inset']), t.get('high', 2.9)
        for p, q in zip(core, core[1:] + core[:1]):
            w = Wall(p, q)
            w.n = (w.t[1], -w.t[0])
            n = int(w.size / 2.7)
            holes = [(w.size * (j + 0.5) / n - 0.6, w.size * (j + 0.5) / n + 0.6, z + (0.3 if j % 2 else 1.1), z + 2.45, self.down(), bool(j % 2)) for j in range(n)]
            self.holes(w, 0, w.size, z + 0.25, z + high, holes, t.get('wall', WHITE))
        return z + high, core

    def miss(self, w, bearing):
        w.n = (w.t[1], -w.t[0])
        return abs((self.bearing(w) - bearing + 180) % 360 - 180) - w.size / 1000

    def collision(self):
        """The whole volume, as convex pieces; a block on pillars can be walked under."""
        low = self.first if self.s.get('open') or self.s.get('kept') else 0.0
        pieces = [(self.ring, low)] + ([(offset(self.ring, -self.s['open']), 0.0)] if self.s.get('open') else [])
        for ring, z in pieces:
            if convex(ring):
                self.a.collide_hull([(*p, h) for p in ring for h in (z, self.top + 0.3)])
            else:
                for tri in tessellate_polygon([[Vector((*p, 0)) for p in ring]]):
                    self.a.collide_hull([(*ring[k], h) for k in tri for h in (z, self.top + 0.3)])

    def inside(self, outline):
        """A point well inside an outline."""
        tri = max(tessellate_polygon([[Vector((*p, 0)) for p in outline]]), key=lambda t: abs(area([outline[k] for k in t])))
        return [round(sum(outline[k][c] for k in tri) / 3, 2) for c in (0, 1)]

    def row(self, outline):
        """The row of art/placements.json."""
        inside = self.inside(outline)
        row = dict(at=list(self.at), front=[round(v, 4) for v in self.front], hides=self.name[3:], replaces=inside)
        if self.s.get('part'):
            return {k: row[k] for k in ('at', 'front')}
        if self.twins:
            row['copies'] = [dict(zip(('at', 'front'), copy_of(outline, self.at, self.front, t))) for t in self.twins]
            row['replaces'] = [inside, *[self.inside(t) for t in self.twins]]
        return dict(row, keepsGround=self.s['kept']) if self.s.get('kept') else row


def frange(lo, hi, step):
    n = max(1, round((hi - lo) / step))
    return [lo + (hi - lo) * (i + 0.5) / n for i in range(n)]


def straight(a, p, b):
    """p lies within 30 cm of the line a-b: it is not a corner."""
    return abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) / math.dist(a, b) < 0.3


def area(ring):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1])) / 2


def convex(ring):
    n = len(ring)
    return all((ring[(i + 1) % n][0] - ring[i][0]) * (ring[(i + 2) % n][1] - ring[i][1])
               - (ring[(i + 1) % n][1] - ring[i][1]) * (ring[(i + 2) % n][0] - ring[i][0]) > -1e-6 for i in range(n))


def flat(a, ring, z, mat, up):
    for t in tessellate_polygon([[Vector((*p, 0)) for p in ring]]):
        face(a, [(*ring[k], z) for k in t], (0, 0, 1 if up else -1), mat)
