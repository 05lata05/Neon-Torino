"""Buildings made of rooms: one gives the plan of each floor as rectangles, this makes walls, doors, windows, stairs, floors,
ceilings, furniture and lamps, and checks that one can walk into every room. Nothing here is a place: the plans are in
build_schools.py and build_sport.py.

Plans are written in the axes of the building on the map: u along it, v to its right hand (metres). The model has x = u, y = -v.
A room: dict(kind, r=(u0, u1, v0, v1), z, h). Two rooms of passage (CIRC) that touch are one open space; any other room gets a
door towards a passage, or towards a neighbour that has one. A `stair` turns half way and has its landing on the side of a
passage; `steps` join two levels (z at one end, z1 at the other). `shut` is a volume nobody enters.
`expo` (exhibition) and `theatre` (no windows) are left without furniture: who calls puts it.
The furniture, the kind of windows and the doors that no plan shows are invented here.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)

from build_circolo_stampa import face, flat, span  # noqa: E402
from sme_parts import flight, hole, rail, wall  # noqa: E402

PLASTER, WHITE, CHIPS, STONE, WOOD = 'M_Wall_Painted', 'M_Paint_White', 'M_Floor_Graniglia', 'M_Luserna_Stone', 'M_Wood_Bench'
GREY, BLACK, DARK, LIGHT = 'M_Metal_Grey', 'M_Metal_Black', 'M_Panel_Dark', 'M_Light_White'
RED, BLUE, GREEN, YELLOW, PLY = 'M_Paint_Red', 'M_Paint_Blue', 'M_Paint_Green', 'M_GTT_Yellow', 'M_Plywood_Orange'
CONCRETE, TILES, FLAT = 'M_Concrete_Stadium', 'M_RoofTiles_Coppi', 'M_Roof_Flat'
CIRC = ('hall', 'stair', 'steps')
FLOORS = dict(gym='M_Floor_Beech', wc=STONE, kitchen=STONE, stair=STONE, steps=STONE, office='M_Floor_Parquet', library='M_Floor_Parquet',
              play='M_Floor_Linoleum', lab='M_Floor_Linoleum', stage='M_Floor_Laminate')
# whose chair it is, and the school: the order is the one of City/RoomPeople.cpp
WHO = ('nobody', 'pupil', 'teacher', 'stands', 'reader', 'clerk', 'visitor', 'eater', 'child', 'laboratory')
NURSERY, PRIMARY, MIDDLE, HIGH, ADULTS = range(5)
CHAIRS = (('Red', ('Red', 'Maroon', 'Granata')), ('Green', ('Green', 'Teal')), ('Yellow', ('Yellow', 'Ochre', 'Orange')))
T_OUT, T_IN, SLAB = 0.36, 0.14, 0.3


def strip(axis, u0, u1, v0, v1, text, jog=0.0):
    """Cuts a rectangle along `axis` in rooms: 'class class*1.5 stair=3.4 wc=4' (=: metres, *: share of what is left).
    jog: every other room is shorter by this much on its v0 side."""
    items, fixed, share = [], 0.0, 0.0
    for w in text.split():
        kind, size, k = w, None, 1.0
        if '=' in w:
            kind, size = w.split('=')
            size = float(size)
            fixed += size
        else:
            if '*' in w:
                kind, k = w.split('*')
                k = float(k)
            share += k
        items.append((kind, size, k))
    a0, a1 = (u0, u1) if axis == 'u' else (v0, v1)
    assert a1 - a0 > fixed - 1e-6, (text, a1 - a0)
    unit, out, a = (a1 - a0 - fixed) / (share or 1), [], a0
    for i, (kind, size, k) in enumerate(items):
        b = a1 if i == len(items) - 1 else round(a + (size if size is not None else unit * k), 3)
        j = jog if jog and i % 2 else 0.0
        out.append(dict(kind=kind, r=(a, b, v0 + j, v1) if axis == 'u' else (u0, u1, a, b)))
        a = b
    return out


def room(kind, u0, u1, v0, v1, **kw):
    return dict(kind=kind, r=(u0, u1, v0, v1), **kw)


def level(z, h, *parts):
    """All the rooms of one storey; a room may have its own z and h."""
    out = []
    for p in parts:
        out += level(z, h, *p) if isinstance(p, (list, tuple)) else [dict(dict(z=z, h=h), **p)]
    return out


class House:
    def __init__(self, a, fit, levels, entries=(), brick='M_Brick_Turin', band=CONCRETE, accent=BLUE, seed=1, small=False, dado='M_Plaster_Ochre'):
        """a: the solid mesh; fit: the mesh of the furniture; levels: lists of rooms from the lowest storey up;
        entries: (u, v) of the doors to the outside, on an outer wall of the lowest storey, or of any room with z < 3."""
        self.a, self.fit, self.levels, self.entries = a, fit, levels, list(entries)
        self.brick, self.band, self.accent, self.small = brick, band, accent, small
        self.dado_mat = dado
        self.rnd, self.lamps, self.used, self.steps = random.Random(seed), [], set(), []
        self.things = []  # furniture that is a model of its own (build_room_props.py): see instances()
        for k, rooms in enumerate(levels):
            for r in rooms:
                u0, u1, v0, v1 = r['r']
                assert u1 - u0 > 0.8 and v1 - v0 > 0.8, r
                r.update(box=(u0, u1, -v1, -v0), doors=[], glass=set(), level=k)
        self.rooms = [r for lv in levels for r in lv]
        for k, rooms in enumerate(levels):
            self.now = rooms
            self.edges(rooms)
            self.corners(rooms)
        for r in self.rooms:
            self.shell(r)
        for r in self.rooms:
            if r['kind'] == 'stair':
                self.stair(r)
            elif r['kind'] == 'steps':
                self.half_flight(r)
        assert len(self.used) == len(self.entries), ('entries not on an outer wall', [e for i, e in enumerate(self.entries) if i not in self.used])
        for i, r in enumerate(self.rooms):
            self.room = i
            self.furnish(r)
        self.solids = len(a.ucx)  # what comes later (roofs, fence) is not in the way of the rooms

    # ---- walls ----
    def edges(self, rooms):
        """Every stretch of line with the rooms on its two sides."""
        found = []
        for ax in (0, 1):
            lines = []
            for c in sorted({round(v, 3) for r in rooms for v in r['box'][ax * 2:ax * 2 + 2]}):
                if not lines or c - lines[-1] > 0.0199:  # two lines closer than that are the same wall
                    lines.append(c)
            for c in lines:
                lo = [r for r in rooms if abs(r['box'][ax * 2 + 1] - c) < 0.021]
                hi = [r for r in rooms if abs(r['box'][ax * 2] - c) < 0.021]
                o = 2 - ax * 2
                cuts = sorted({round(v, 3) for r in lo + hi for v in r['box'][o:o + 2]})
                last = None
                for s0, s1 in zip(cuts, cuts[1:]):
                    if s1 - s0 < 0.03:
                        continue
                    m = (s0 + s1) / 2
                    p = next((r for r in lo if r['box'][o] < m < r['box'][o + 1]), None)
                    q = next((r for r in hi if r['box'][o] < m < r['box'][o + 1]), None)
                    if p is None and q is None:
                        last = None
                        continue
                    if last and last[4] is p and last[5] is q and abs(last[3] - s0) < 0.04:
                        last[3] = s1
                    else:
                        last = [ax, c, s0, s1, p, q]
                        found.append(last)
        doors = self.doors([e for e in found if e[4] and e[5]])
        for i, e in enumerate(found):
            if e[4] and e[5]:
                self.partition(e, doors.get(id(e)))
            else:
                self.outer(e, rooms)

    def corners(self, rooms):
        """Where the building turns inwards the two walls stop at the corner: a pillar closes the gap between them."""
        for x, y in {(round(x, 3), round(y, 3)) for r in rooms for x in r['box'][:2] for y in r['box'][2:]}:
            at = {(i, j): next((r for r in rooms if r['box'][0] < x + i * 0.05 < r['box'][1] and r['box'][2] < y + j * 0.05 < r['box'][3]), None)
                  for i in (-1, 1) for j in (-1, 1)}
            empty = [k for k, r in at.items() if r is None]
            if len(empty) == 1:
                i, j = -empty[0][0], -empty[0][1]
                r, t = at[i, j], T_OUT + 0.004
                if r['kind'] != 'shut':
                    span(self.a, (min(x, x + i * t), max(x, x + i * t)), (min(y, y + j * t), max(y, y + j * t)), (r['z'], r['z'] + r['h'] - 0.03), PLASTER, True)

    def side(self, r, e):
        """Which side of room r the edge is on: 'x0', 'x1', 'y0', 'y1'."""
        return 'xy'[e[0]] + ('1' if e[4] is r else '0')

    def doors(self, inner):
        """Chooses the edge where each closed room has its door."""
        out, reached = {}, set()
        near = {}
        for e in inner:
            for r, s in ((e[4], e[5]), (e[5], e[4])):
                near.setdefault(id(r), []).append((e, s))
        rooms = {id(r): r for e in inner for r in e[4:6]}
        # passages that touch are one space; only those with a stair or an entrance are reached from the start
        body = {}
        for i, r in rooms.items():
            if r['kind'] in CIRC and i not in body:
                group, todo = [], [i]
                while todo:
                    j = todo.pop()
                    if j not in body:
                        body[j] = group
                        group.append(j)
                        todo += [id(s) for _e, s in near[j] if s['kind'] in CIRC]

        def doorway(r):
            b = r['box']
            return any(b[0] - 0.1 < u < b[1] + 0.1 and b[2] - 0.1 < -v < b[3] + 0.1 for u, v in self.entries)
        for i, g in body.items():
            if any(rooms[j]['kind'] == 'stair' or doorway(rooms[j]) for j in g):
                reached.add(i)
        grew = True
        while grew:
            grew = False
            for want in (1.9, 1.15):
                for i, r in rooms.items():
                    if i in reached or r['kind'] == 'shut':
                        continue
                    ways = [(e[3] - e[2], e, s['kind'] == 'hall') for e, s in near[i] if id(s) in reached and s['kind'] not in ('stair', 'steps', 'shut')
                            and e[3] - e[2] > want and abs(s['z'] - r['z']) < 0.02]
                    if ways:
                        best = max(ways, key=lambda w: (w[2], w[0], -w[1][1]))[1]
                        out[id(best)] = True
                        reached.update(body.get(i, [i]))
                        grew = True
        return out

    def line(self, e, flip=False):
        ax, c, s0, s1 = e[:4]
        p, q = ((c, s0), (c, s1)) if ax == 0 else ((s1, c), (s0, c))  # its right hand looks to + of the axis
        return (q, p) if flip else (p, q)

    def partition(self, e, door):
        ax, c, s0, s1, lo, hi = e
        kinds = (lo['kind'], hi['kind'])
        length = s1 - s0
        z0, z1 = min(lo['z'], hi['z']), max(lo['z'] + lo['h'], hi['z'] + hi['h'])
        z0 = min(z0, lo.get('z1', z0), hi.get('z1', z0))
        if all(r['kind'] in ('hall', 'steps') for r in (lo, hi)) and any(r['kind'] == 'steps' and ax == self.climb(r) for r in (lo, hi)):
            # at the end of a flight the wall starts from the floor there, or it would hang in the passage of the storey below
            z0 = min((r['z1'] if (r is lo) == (r['up'] > 0) else r['z']) if r['kind'] == 'steps' else r['z'] for r in (lo, hi))
        holes = []
        for r in (lo, hi):
            if r['kind'] == 'stair' and not r.get('side'):
                other = hi if r is lo else lo
                deep = r['box'][ax * 2 + 1] - r['box'][ax * 2]
                if other['kind'] == 'hall' and length > 2.0 and abs(other['z'] - r['z']) < 0.02 and deep > 4.9:
                    r['side'] = self.side(r, e)
        circ = [r for r in (lo, hi) if r['kind'] in CIRC]
        if len(circ) == 2:
            open_ = True
            for r, o in ((lo, hi), (hi, lo)):
                if r['kind'] == 'stair':
                    open_ = open_ and r.get('side') == self.side(r, e) and o['kind'] == 'hall'
                elif r['kind'] == 'steps':
                    open_ = open_ and ax == self.climb(r)
                    if open_:
                        b = r['box']
                        end = r['z1'] if (e[4] is r) == (r['up'] > 0) else r['z']
                        open_ = abs(o['z'] - end) < 0.03
                elif o['kind'] == 'hall':
                    open_ = open_ and abs(o['z'] - r['z']) < 0.02
            if open_ and kinds == ('hall', 'hall') and abs(lo['h'] - hi['h']) < 0.02:
                return  # one space
            if open_:
                b = max(r['z'] for r in circ if r['kind'] != 'steps')
                top = min(r['z'] + r['h'] for r in circ if r['kind'] != 'steps') - SLAB + 0.02
                holes = [hole(length / 2, length - 0.02, b, top, 'gap')]
                if length < 0.5:
                    holes = []
        elif door:
            w = min(1.8 if 'gym' in kinds else 1.0 if length < 1.6 else 1.1, length - 0.2)
            at = length / 2 if length < 3 else (1.1 if self.rnd.random() < 0.5 else length - 1.1)
            if 'gym' in kinds or length > 3 and ('chapel' in kinds or 'stage' in kinds):
                at = length / 2
            b = max(lo['z'], hi['z'])
            holes = [hole(at, w, b, b + 2.15, 'door')]
            s = s0 + at if ax == 0 else s1 - at
            for r in (lo, hi):
                r['doors'].append((self.side(r, e), s, w))
        if holes and holes[0]['kind'] == 'gap' and holes[0]['e'] > z1 - 0.32 and length < 0.1:
            return
        p, q = self.line(e)
        o = T_IN / 2
        self.dado(e, lo, holes)
        self.dado(e, hi, holes)
        k0, k1 = self.beyond(ax, c, s0, -1), self.beyond(ax, c, s1, 1)
        holes = [dict(h, c=h['c'] + (k0 if ax == 0 else k1)) for h in holes]
        s0, s1 = s0 - k0, s1 + k1
        for h in holes:  # an opening as wide as the room must stay inside a wall that stops short of the outer face
            b0, b1 = max(0.01, h['c'] - h['w'] / 2), min(s1 - s0 - 0.01, h['c'] + h['w'] / 2)
            h.update(c=(b0 + b1) / 2, w=b1 - b0)
        p, q = self.line([ax, c, s0, s1])
        p, q = ((p[0] + o, p[1]), (q[0] + o, q[1])) if ax == 0 else ((p[0], p[1] + o), (q[0], q[1] + o))
        wall(self.a, p, q, z0 - (SLAB if z0 > 1 else 0), z1 - 0.02, holes, PLASTER, PLASTER, T_IN)

    def beyond(self, ax, c, s, way):
        """How far a partition goes past its end: short of the outer face, up to the next one on the same line, or round a corner
        (a few mm less than the other wall, so that no two faces lie on each other)."""
        if self.shell_at(ax, c, s):
            return -0.06
        two = []
        for i in (-1, 1):
            x, y = (c + i * 0.05, s + way * 0.05) if ax == 0 else (s + way * 0.05, c + i * 0.05)
            two.append(next(r for r in self.now if r['box'][0] <= x <= r['box'][1] and r['box'][2] <= y <= r['box'][3]))
        return 0.0 if two[0] is not two[1] else T_IN / 2 - 0.004 * (1 + ax)

    def shell_at(self, ax, c, s):
        """Is this end of a partition on the outside of the building?"""
        for i in (-1, 1):
            for j in (-1, 1):
                x, y = (c + i * 0.05, s + j * 0.05) if ax == 0 else (s + j * 0.05, c + i * 0.05)
                if not any(r['box'][0] <= x <= r['box'][1] and r['box'][2] <= y <= r['box'][3] for r in self.now):
                    return True
        return False

    def dado(self, e, r, holes, thick=T_IN / 2):
        """The washable paint on the lower part of the walls of a school, between the doors."""
        if r['kind'] in ('stair', 'steps', 'shut', 'chapel', 'office', 'store'):
            return
        ax, c, s0, s1 = e[:4]
        side = -1 if abs(r['box'][ax * 2 + 1] - c) < 0.02 else 1  # the room is on this side of the line
        length, mat = s1 - s0, 'M_Plaster_Cream' if r['kind'] in ('wc', 'kitchen') else self.dado_mat
        # holes are measured from the first end of the line, which runs backwards on the axis y = c
        cuts = []
        for h in holes:
            if h['kind'] in ('door', 'gap') or h['b'] < r['z'] + 1.0:
                m = h['c'] if ax == 0 else length - h['c']
                low = h['b'] - r['z'] if h['kind'] not in ('door', 'gap') else 0
                cuts.append((m - h['w'] / 2 - 0.07, m + h['w'] / 2 + 0.07, low))
        at, z, o = 0.0, r['z'], c + side * (thick + 0.006)

        def quad(a, b, h):
            if b - a > 0.05 and h > 0.1:
                k = [(o, s0 + a), (o, s0 + b)] if ax == 0 else [(s0 + a, o), (s0 + b, o)]
                face(self.a, [(*k[0], z), (*k[1], z), (*k[1], z + h), (*k[0], z + h)], (side, 0, 0) if ax == 0 else (0, side, 0), mat)
        for a, b, low in sorted(cuts):
            quad(at, a, 1.25)
            quad(max(at, a), b, low - 0.08)
            at = max(at, b)
        quad(at, length, 1.25)

    def outer(self, e, rooms):
        ax, c, s0, s1, lo, hi = e
        r = lo or hi
        out = 1 if lo else -1
        p, q = self.line(e, flip=hi is not None)
        length, z, h, kind = s1 - s0, r['z'], r['h'], r['kind']
        low = min(z, r.get('z1', z))
        first = low < 3 and not any(o is not r and o['level'] < r['level'] and self.over(o, r) for o in self.rooms)
        n = (out, 0) if ax == 0 else (0, out)
        holes = []

        def pos(t):  # distance from p of a point of the line
            v = s0 + t
            return t if (p[1] if ax == 0 else p[0]) < (q[1] if ax == 0 else q[0]) else length - t, v
        entry = None
        for i, (u, v) in enumerate(self.entries):
            x, y = u, -v
            g, w = (x, y) if ax == 0 else (y, x)
            if i not in self.used and abs(g - c) < 0.3 and s0 + 0.9 < w < s1 - 0.9 and first and kind != 'shut':
                self.used.add(i)
                entry = pos(w - s0)[0]
                wide = min(2.4, length - 0.8)
                holes.append(hole(entry, wide, z, z + 2.35, 'door'))
                r['doors'].append((self.side(r, e), w, wide))
                self.porch((c, w) if ax == 0 else (w, c), n, z, wide)
                break
        x, y = ((c + n[0] * 0.5, 0) if ax == 0 else (0, c + n[1] * 0.5))
        size = dict(gym=(2.2, min(2.8, h - 2.2), h - 0.8, 2.7), wc=(0.9, 1.75, h - 0.65, 1.8), stair=(1.2, 1.9, h - 0.6, 2.2), hall=(2.0, 0.45, h - 0.65, 2.6),
                    kitchen=(1.4, 1.2, h - 0.6, 2.2), shut=(1.2, 1.0, h - 0.7, 2.6), store=(0.9, 1.75, h - 0.65, 2.6), steps=(1.0, 2.3, h - 0.6, 2.2),
                    chapel=(0.9, 1.9, h - 0.9, 2.6), play=(1.9, 0.6, h - 0.65, 2.35),
                    expo=(1.25, 0.9, h - 0.6, 2.45), theatre=(9, 0, 0, 9)).get(kind, (1.9, 0.95, h - 0.55, 2.35))
        w, b, t, step = size
        if kind == 'steps':
            t = max(t, 2.9)
        m = int((length - 0.7) / step) if length > w + 0.9 else 0
        if t - b > 0.4:
            for i in range(m):
                at = length / 2 + (i - (m - 1) / 2) * step
                if entry is not None and abs(at - entry) < (holes[0]['w'] + w) / 2 + 0.25:
                    continue
                v = (p[1] + (q[1] - p[1]) * at / length) if ax == 0 else (p[0] + (q[0] - p[0]) * at / length)
                mid = (c + n[0] * 0.5, v) if ax == 0 else (v, c + n[1] * 0.5)
                if any(o is not r and o['box'][0] < mid[0] < o['box'][1] and o['box'][2] < mid[1] < o['box'][3]
                       and o['z'] - 0.4 < z + t and o['z'] + o['h'] + 0.6 > z + b for o in self.rooms):
                    continue  # it would look into another body of the building
                holes.append(hole(at, w, z + b, z + t, 'dark' if kind == 'shut' else 'open', 0.45 if kind in ('chapel', 'expo') else 0, 2 if w > 1 else 1,
                                  (0.32,) if t - b > 1.7 and w > 1 else ()))
                r['glass'].add(self.side(r, e))
        top = z + h
        wall(self.a, p, q, low - (SLAB if not first else 0.0), top, holes, self.brick, PLASTER, T_OUT, caps=False)
        self.dado(e, r, holes if (p[ax ^ 1] < q[ax ^ 1]) == (ax == 0) else [dict(h, c=length - h['c']) for h in holes], T_OUT)

        def belt(z0, z1, o, mat):
            u = ((q[0] - p[0]) / length, (q[1] - p[1]) / length)
            a0, a1 = (p[0] - u[0] * 0.04, p[1] - u[1] * 0.04), (q[0] + u[0] * 0.04, q[1] + u[1] * 0.04)
            k = [(a0[0] + n[0] * o, a0[1] + n[1] * o), (a1[0] + n[0] * o, a1[1] + n[1] * o)]
            face(self.a, [(*k[0], z0), (*k[1], z0), (*k[1], z1), (*k[0], z1)], (*n, 0), mat)
            for zz, k3 in ((z1, 1), (z0, -1)):
                face(self.a, [(*p, zz), (*q, zz), (*k[1], zz), (*k[0], zz)], (0, 0, k3), mat)
        if self.band:
            belt(top - 0.34, top, 0.05, self.band)
        if first and low > 0.05:
            u = ((q[0] - p[0]) / length, (q[1] - p[1]) / length)
            face(self.a, [(*p, -0.05), (*q, -0.05), (*q, low), (*p, low)], (*n, 0), self.band or STONE)
            if low > 0.3:
                span(self.a, *(((min(p[0], p[0] - n[0] * 0.3), max(p[0], p[0] - n[0] * 0.3)), (s0, s1)) if ax == 0 else
                               ((s0, s1), (min(p[1], p[1] - n[1] * 0.3), max(p[1], p[1] - n[1] * 0.3)))), (0, low), None, True)
            del u

    @staticmethod
    def over(o, r):
        a, b = o['box'], r['box']
        return min(a[1], b[1]) - max(a[0], b[0]) > 0.5 and min(a[3], b[3]) - max(a[2], b[2]) > 0.5

    def porch(self, at, n, z, wide):
        """Landing, steps down to the ground, canopy and, above 60 cm, handrails."""
        t = (-n[1], n[0])
        w = wide / 2 + 0.5

        def p(o, s):
            return at[0] + n[0] * o + t[0] * s, at[1] + n[1] * o + t[1] * s

        def box(o0, o1, s0, s1, z0, z1, mat, hard=False):
            c = [p(o, s) for o in (o0, o1) for s in (s0, s1)]
            span(self.a, (min(c[0][0], c[3][0]), max(c[0][0], c[3][0])), (min(c[0][1], c[3][1]), max(c[0][1], c[3][1])), (z0, z1), mat, hard)
        if z > 0.05:
            box(0, 1.5, -w, w, -0.05, z, STONE, True)
            m = max(1, math.ceil(z / 0.165))
            c0, c1 = p(1.5 + 0.31 * m, 0), p(1.5, 0)
            axis = 'x' if n[0] else 'y'
            along, across = ((c0[0], c1[0]), (c0[1] - w, c0[1] + w)) if axis == 'x' else ((c0[1], c1[1]), (c0[0] - w, c0[0] + w))
            flight(self.a, *((along, across) if axis == 'x' else (across, along)), 0.0, z, m, 0.31, axis, STONE, STONE)
            if z > 0.6:
                for s in (-w, w):
                    rail(self.a, [(*p(0.05, s), z), (*p(1.5, s), z), (*p(1.5 + 0.31 * m, s), 0.0)], BLACK, 1.0, 0.28)
        box(-0.05, 2.0, -w - 0.2, w + 0.2, z + 2.75, z + 2.95, self.accent)
        self.lamps.append((*p(1.0, 0), z + 2.6, 220, 9, 0))
        self.steps.append((p(1.5 + 0.31 * max(0, math.ceil(z / 0.165)) + 0.6, 0), n))

    # ---- floors, ceilings, stairs ----
    def shell(self, r):
        x0, x1, y0, y1 = r['box']
        z, h, kind = r['z'], r['h'], r['kind']
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if kind == 'shut':
            return
        below = any(o['kind'] == 'stair' and o['level'] == r['level'] - 1 and self.over(o, r) for o in self.rooms) if kind == 'stair' else False
        if kind != 'steps' and not (kind == 'stair' and below):
            flat(self.a, ring, z, FLOORS.get(kind, CHIPS))
            span(self.a, (x0, x1), (y0, y1), (z - SLAB, z), None, True)
        above = any(o['kind'] == 'stair' and o['level'] == r['level'] + 1 and self.over(o, r) for o in self.rooms) if kind == 'stair' else False
        r['above'], r['below'] = above, below
        top = max(z, r.get('z1', z)) + h - SLAB if kind == 'steps' else z + h - SLAB
        if kind == 'steps' and any(o['kind'] == 'steps' and o['level'] == r['level'] + 1 and self.over(o, r) for o in self.rooms):
            top = None
        if top is not None and not above:
            flat(self.a, ring, top, PLASTER, down=True)
            if kind != 'steps':
                span(self.a, (x0, x1), (y0, y1), (top, top + 0.1), None, True)
            area = (x1 - x0) * (y1 - y0)
            nx, ny = max(1, round((x1 - x0) / 5.5)), max(1, round((y1 - y0) / 5.5))
            for i in range(nx):
                for j in range(ny):
                    x, y = x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny
                    s = 0.55 if area > 12 else 0.3
                    flat(self.a, [(x - s, y - 0.15), (x + s, y - 0.15), (x + s, y + 0.15), (x - s, y + 0.15)], top - 0.03, LIGHT, down=True)
            rank = 0 if kind in ('hall', 'gym') else 1 if area > 30 else 2
            k = max(1, round(max(x1 - x0, y1 - y0) / 16)) if kind in ('hall', 'gym', 'canteen') else 1
            for i in range(k):
                f = (i + 0.5) / k
                x, y = (x0 + (x1 - x0) * f, (y0 + y1) / 2) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2, y0 + (y1 - y0) * f)
                self.lamps.append((x, y, top - 0.35, 900 if kind == 'gym' else 420, 18 if kind == 'gym' else 12, rank * 10 + r['level']))

    def stair(self, r):
        if not r['above'] and not r['below']:
            return
        assert r.get('side'), ('a stair with no passage beside it', r['r'], r['level'])
        x0, x1, y0, y1 = r['box']
        axis = r['side'][0]
        # a: from the landing side inwards; b: across
        a0, a1, s = ((x1 - 0.0, x0 + T_OUT, -1) if r['side'][1] == '1' else (x0, x1 - T_OUT, 1)) if axis == 'x' else \
                    ((y1, y0 + T_OUT, -1) if r['side'][1] == '1' else (y0, y1 - T_OUT, 1))
        b0, b1 = (y0 + 0.1, y1 - 0.1) if axis == 'x' else (x0 + 0.1, x1 - 0.1)
        up = next((o for o in self.rooms if o['kind'] == 'stair' and o['level'] == r['level'] + 1 and self.over(o, r)), None) if r['above'] else None
        gap = 0.16
        mid = (b0 + b1) / 2

        def lay(p0, p1, q0, q1, z, mat=STONE):
            box = ((min(p0, p1), max(p0, p1)), (q0, q1))
            x, y = box if axis == 'x' else box[::-1]
            flat(self.a, [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], z, mat)
            flat(self.a, [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], z - 0.25, PLASTER, down=True)
            span(self.a, x, y, (z - 0.25, z), None, True)
            for e, d in ((p0, -s), (p1, s)):
                k = [(e, q0), (e, q1)] if axis == 'x' else [(q0, e), (q1, e)]
                face(self.a, [(*k[0], z - 0.25), (*k[1], z - 0.25), (*k[1], z), (*k[0], z)], (d, 0, 0) if axis == 'x' else (0, d, 0), PLASTER)

        def pt(a, b, z):
            return (a, b, z) if axis == 'x' else (b, a, z)
        ref = up or r
        rise = (up['z'] - r['z']) if up else (r['z'] - next(o for o in self.rooms if o['kind'] == 'stair' and o['level'] == r['level'] - 1 and self.over(o, r))['z'])
        n = math.ceil(rise / 0.175 / 2)
        run = n * 0.28
        far = 1.25
        near = abs(a1 - a0) - far - run
        assert near > 0.95, ('stair too short', r['r'], near)
        e0, e1 = a0 + s * near, a0 + s * (near + run)
        if r['below']:
            lay(a0, e0, b0 - 0.1, b1 + 0.1, r['z'])
        if up:
            zm = r['z'] + rise / 2
            for (q0, q1), (h0, h1), (f, g) in (((b0, mid - gap / 2), (r['z'], zm), (e0, e1)), ((mid + gap / 2, b1), (zm, up['z']), (e1, e0))):
                flight(self.a, *(((f, g), (q0, q1)) if axis == 'x' else ((q0, q1), (f, g))), h0, h1, n, 0.28, axis, STONE, PLASTER, 0.22)
            lay(e1, a1, b0 - 0.1, b1 + 0.1, zm)
            rail(self.a, [pt(e0, mid - gap / 2 - 0.04, r['z']), pt(e1, mid - gap / 2 - 0.04, zm)], BLACK, 1.0, 0.3)
            rail(self.a, [pt(e1, mid + gap / 2 + 0.04, zm), pt(e0, mid + gap / 2 + 0.04, up['z'])], BLACK, 1.0, 0.3)
        else:  # the last storey: nothing climbs from here, a rail closes the well
            rail(self.a, [pt(e0, b0, r['z']), pt(e0, mid, r['z'])], BLACK, 1.0, 0.15)
        del ref

    @staticmethod
    def climb(r):
        return 0 if r['up_axis'] == 'u' else 1

    def half_flight(self, r):
        """steps: from z at one end to z1 at the other. up_axis 'u' or 'v'; up: +1 if it climbs towards larger x (y)."""
        x0, x1, y0, y1 = r['box']
        n = math.ceil(abs(r['z1'] - r['z']) / 0.172)
        run = n * 0.3
        ax = self.climb(r)
        lo, hi = (x0, x1) if ax == 0 else (y0, y1)
        across = (y0 + 0.07, y1 - 0.07) if ax == 0 else (x0 + 0.07, x1 - 0.07)
        s = r['up']
        a, b = (lo, hi) if s > 0 else (hi, lo)
        k = (hi - lo - run) / 2
        assert k > 0.15, ('steps too short', r['r'], run)
        for p, q, z in ((a, a + s * k, r['z']), (b - s * k, b, r['z1'])):
            box = ((min(p, q), max(p, q)), across)
            x, y = box if ax == 0 else box[::-1]
            span(self.a, x, y, (z - 0.25, z), STONE, True)
        f = (a + s * k, b - s * k)
        flight(self.a, *((f, across) if ax == 0 else (across, f)), r['z'], r['z1'], n, 0.3, 'x' if ax == 0 else 'y', STONE, PLASTER, 0.2)
        for o in (across[0] + 0.1, across[1] - 0.1):
            rail(self.a, [(f[0], o, r['z']), (f[1], o, r['z1'])] if ax == 0 else [(o, f[0], r['z']), (o, f[1], r['z1'])], BLACK, 0.95, 0.4)

    # ---- roofs ----
    def roof(self, kind, u0, u1, v0, v1, z, rise=2.2, mat=TILES, axis=None, over=0.6):
        x0, x1, y0, y1 = u0, u1, -v1, -v0
        a = self.a
        if kind == 'flat':
            flat(a, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z + 0.12, FLAT)
            span(a, (x0, x1), (y0, y1), (z - 0.1, z + 0.1), None, True)
            for x, y in (((x0 - 0.1, x1 + 0.1), (y0 - 0.1, y0 + 0.2)), ((x0 - 0.1, x1 + 0.1), (y1 - 0.2, y1 + 0.1)), ((x0 - 0.1, x0 + 0.2), (y0, y1)), ((x1 - 0.2, x1 + 0.1), (y0, y1))):
                span(a, x, y, (z - 0.02, z + 0.45), self.band or CONCRETE)
            return
        X0, X1, Y0, Y1 = x0 - over, x1 + over, y0 - over, y1 + over
        long_x = (X1 - X0 >= Y1 - Y0) if axis is None else axis == 'u'
        half = min(X1 - X0, Y1 - Y0) / 2 if kind == 'hip' else 0.0
        t = z + 0.12 + rise
        if long_x:
            m = (Y0 + Y1) / 2
            r0, r1 = (X0 + half, m, t), (X1 - half, m, t)
        else:
            m = (X0 + X1) / 2
            r0, r1 = (m, Y0 + half, t), (m, Y1 - half, t)
        e = z + 0.12
        c = [(X0, Y0, e), (X1, Y0, e), (X1, Y1, e), (X0, Y1, e)]
        sides = [(c[0], c[1], r1, r0), (c[2], c[3], r0, r1), (c[1], c[2], r1), (c[3], c[0], r0)] if long_x else \
                [(c[1], c[2], r1, r0), (c[3], c[0], r0, r1), (c[0], c[1], r0), (c[2], c[3], r1)]
        for i, s in enumerate(sides):
            if len({tuple(round(k, 3) for k in v) for v in s}) < 3:
                continue
            s = [v for j, v in enumerate(s) if j == 0 or math.dist(v, s[j - 1]) > 0.01]
            p, q = s[0], s[1]
            d = math.dist(p, q)
            w = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
            uvs = []
            for v in s:
                g = (v[0] - p[0]) * w[0] + (v[1] - p[1]) * w[1]
                f = math.sqrt(max(0, math.dist(v, p) ** 2 - g * g))
                uvs.append((g, f))
            wallish = kind == 'gable' and i > 1
            face(a, s, (0, 0, 1) if not wallish else ((w[1], -w[0], 0)), mat if not wallish else self.brick, uvs)
        flat(a, [v[:2] for v in c], e - 0.18, WHITE, down=True)
        for p, q in zip(c, c[1:] + c[:1]):
            face(a, [(p[0], p[1], e - 0.18), (q[0], q[1], e - 0.18), q, p], (q[1] - p[1], p[0] - q[0], 0), WHITE)
        a.collide_hull([*c, r0, r1])

    # ---- furniture ----
    def thing(self, model, x, y, dx, dy, z, scale=1.0, who=None):
        """SM_Room_<model> at (x, y), its front towards (dx, dy). who: whose chair it is (WHO); 'stands': a place without a chair."""
        self.things.append((model, x, y, dx, dy, z, scale, who, self.room))

    def instances(self, frame, more=(), stage=ADULTS, number=0):
        """Rows for `instances` in art/placements.json, added to those of `more`. Chairs have two numbers more, read by City/RoomPeople:
        ten times the stage of the school (STAGES) plus whose chair it is (WHO), and the room (number of the building x 1000 + its own)."""
        out = {k: list(v) for k, v in dict(more).items()}
        for model, x, y, dx, dy, z, scale, who, room_ in self.things:
            if stage == PRIMARY and (model == 'Desk' or who == 'pupil'):
                scale = round(scale * 0.83, 2)  # desks and chairs for children
            row = [*frame.world(x, y), frame.heading(dx, dy), scale, round(z - 0.05, 2)]  # they are placed from the sidewalk, at 5 cm
            if who:
                row += [stage * 10 + WHO.index(who), number * 1000 + room_]
            if who != 'stands':
                out.setdefault('SM_Room_' + model, []).append(row)
        return out

    def stands(self, frame, stage=ADULTS, number=0):
        """Rows for `stands`: where a teacher stands by the board, as the rows of the chairs."""
        return [[*frame.world(x, y), frame.heading(dx, dy), 1.0, round(z - 0.05, 2), stage * 10 + WHO.index(who), number * 1000 + room_]
                for _m, x, y, dx, dy, z, _s, who, room_ in self.things if who == 'stands']

    def furnish(self, r):
        kind = r['kind']
        if kind in ('stair', 'steps', 'shut'):
            return
        x0, x1, y0, y1 = r['box']
        z = r['z']
        f, rnd = self.fit, self.rnd
        pad = 0.42
        X0, X1, Y0, Y1 = x0 + pad, x1 - pad, y0 + pad, y1 - pad
        keep = []
        for side, s, w in r['doors']:
            w = w / 2 + 0.55
            deep = 1.7
            keep.append({'x0': (x0, x0 + deep, s - w, s + w), 'x1': (x1 - deep, x1, s - w, s + w),
                         'y0': (s - w, s + w, y0, y0 + deep), 'y1': (s - w, s + w, y1 - deep, y1)}[side])

        def free(b):
            return b[0] >= X0 - 0.07 and b[1] <= X1 + 0.07 and b[2] >= Y0 - 0.07 and b[3] <= Y1 + 0.07 and \
                not any(b[0] < k[1] and b[1] > k[0] and b[2] < k[3] and b[3] > k[2] for k in keep)

        def box(x, y, h, mat, hard=False):
            span(f, x, y, h, mat)
            if hard:
                span(self.a, x, y, h, None, True)

        def put(b, room_=0.0):
            b = (min(b[0], b[1]), max(b[0], b[1]), min(b[2], b[3]), max(b[2], b[3]))
            if not free(b):
                return False
            keep.append((b[0] - room_, b[1] + room_, b[2] - room_, b[3] + room_))
            return True

        def table(x, y, w, d, h, top, legs=GREY):
            span(f, (x - w / 2, x + w / 2), (y - d / 2, y + d / 2), (z + h - 0.03, z + h), top)
            for i in (-1, 1):
                e = x + i * (w / 2 - 0.05)
                span(f, (e - 0.02, e + 0.02), (y - d / 2 + 0.04, y + d / 2 - 0.04), (z, z + h - 0.03), legs)

        def chair(x, y, dx, dy, h, mat, who):  # it looks towards (dx, dy)
            colour = next((c for c, words in CHAIRS if any(w in mat for w in words)), None)
            self.thing('Chair' + ('|Room_Chair_' + colour if colour else ''), x, y, dx, dy, z, round(h / 0.44, 2), who)
        walls = []
        for name in ('y0', 'y1', 'x0', 'x1'):
            length = x1 - x0 if name[0] == 'y' else y1 - y0
            busy = sum(1 for d in r['doors'] if d[0] == name)
            walls.append((name in r['glass'], busy, -length if kind in ('gym', 'chapel', 'stage') else length, name))
        blank = min(walls)[3]

        def frame(name):
            """From a wall: point(t across, s inwards), and the direction inwards."""
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            return {'y0': (lambda t, s: (cx + t, y0 + s), (0, 1), x1 - x0, y1 - y0), 'y1': (lambda t, s: (cx - t, y1 - s), (0, -1), x1 - x0, y1 - y0),
                    'x0': (lambda t, s: (x0 + s, cy - t), (1, 0), y1 - y0, x1 - x0), 'x1': (lambda t, s: (x1 - s, cy + t), (-1, 0), y1 - y0, x1 - x0)}[name]

        def on(name, t0, t1, s0, s1):
            p = frame(name)[0]
            a, b = p(t0, s0), p(t1, s1)
            return (min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]))

        def slab(name, t0, t1, s0, s1, h0, h1, mat, hard=False):
            b = on(name, t0, t1, s0, s1)
            box(b[:2], b[2:], (z + h0, z + h1), mat, hard)
        if kind in ('class', 'lab', 'stage', 'chapel'):
            p, d, width, depth = frame(blank)
            back = (-d[0], -d[1])
            if kind == 'chapel':
                slab(blank, -min(3, width / 2 - 1), min(3, width / 2 - 1), 0.4, 3.0, 0, 0.16, STONE, True)
                slab(blank, -1.1, 1.1, 1.4, 2.1, 0.16, 1.05, 'M_Marble_White', True)
                slab(blank, -0.06, 0.06, 0.4, 0.46, 1.6, 3.4, WOOD)
                slab(blank, -0.6, 0.6, 0.4, 0.46, 2.7, 2.82, WOOD)
            else:
                w = min(1.9, width * 0.27)
                if kind == 'stage':
                    slab(blank, -w, w, 0.07 + T_OUT * 0.8, 0.13 + T_OUT * 0.8, 0.95, 2.15, DARK)
                else:  # a slate in its wooden frame
                    slab(blank, -w - 0.05, w + 0.05, 0.07 + T_OUT * 0.8, 0.115 + T_OUT * 0.8, 0.95, 2.2, WOOD)
                    slab(blank, -w, w, 0.1 + T_OUT * 0.8, 0.12 + T_OUT * 0.8, 1.0, 2.15, BLACK)
                slab(blank, -w, w, 0.1 + T_OUT * 0.8, 0.2 + T_OUT * 0.8, 0.88, 0.94, GREY)
                b = on(blank, -0.75, 0.75, 1.2, 1.85)
                if put(b, 0.3):
                    x, y = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
                    self.thing('Teacher_Desk', x, y, *back, z)
                    span(self.a, b[:2], b[2:], (z, z + 0.76), None, True)
                    chair(*p(0, 0.95), *d, 0.46, self.accent, 'teacher')
                    self.thing('', *p(1.15, 0.95), *d, z, 1.0, 'stands')
                    if len(self.things) % 3 == 0:
                        self.thing('Plant_Small', *p(0.55, 1.5), *d, z + 0.76)
                if kind != 'stage':
                    self.thing('Clock', *p(w - 0.3, 0.07 + T_OUT * 0.8), *d, z + 2.5)
            bench = kind in ('chapel', 'stage')
            wide, pitch, dv = (3.0, 4.2, 1.05) if bench else (1.3, 2.05, 1.5)
            cols = max(1, int((width - 1.0 + pitch - wide) / pitch))
            s = 3.9 if kind == 'chapel' else 2.95
            count = 0
            while s < depth - 0.75 and count < (400 if bench else 15 if not self.small else 12):
                for i in range(cols):
                    t = (i - (cols - 1) / 2) * pitch
                    if bench:
                        b = on(blank, t - wide / 2, t + wide / 2, s - 0.25, s + 0.25)
                        if put(b):
                            mat = WOOD if kind == 'chapel' else self.accent
                            slab(blank, t - wide / 2, t + wide / 2, s - 0.2, s + 0.2, 0.4, 0.45, mat)
                            slab(blank, t - wide / 2, t + wide / 2, s + 0.2, s + 0.25, 0.0, 0.88, mat)
                            span(self.a, b[:2], b[2:], (z, z + 0.85), None, True)
                            count += 5
                        continue
                    b = on(blank, t - wide / 2, t + wide / 2, s - 0.25, s + 0.75)
                    if not put(b):
                        continue
                    count += 1
                    c = p(t, s)
                    b2 = on(blank, t - wide / 2, t + wide / 2, s - 0.25, s + 0.25)
                    if kind == 'class':  # two single desks side by side
                        for k in (-0.33, 0.33):
                            self.thing('Desk', *p(t + k, s), *back, z)
                    else:
                        table(*c, b2[1] - b2[0], b2[3] - b2[2], 0.72, WHITE)
                    span(self.a, b2[:2], b2[2:], (z, z + 0.72), None, True)
                    for k in (-0.33, 0.33):
                        chair(*p(t + k, s + 0.48), *back, 0.44, self.accent, 'pupil' if kind == 'class' else 'laboratory')
                        if kind == 'lab':
                            slab(blank, t + k - 0.24, t + k + 0.24, s - 0.16, s - 0.13, 0.8, 1.1, BLACK)
                            slab(blank, t + k - 0.04, t + k + 0.04, s - 0.16, s - 0.12, 0.72, 0.82, GREY)
                s += dv
            for name in ('x0', 'x1', 'y0', 'y1'):  # a cupboard and a notice board on the other blank walls
                if name != blank and name not in r['glass'] and not bench:
                    ln = frame(name)[2]
                    for t in (-ln / 2 + 1.1, ln / 2 - 1.1):
                        b = on(name, t - 0.5, t + 0.5, 0.42, 0.85)
                        if put(b):
                            slab(name, t - 0.5, t + 0.5, 0.42, 0.85, 0, 1.9, rnd.choice((GREY, self.accent, 'M_Plaster_Cream')), True)
                            break
        elif kind == 'play':
            spots = [(x, y) for x in _spread(X0 + 1, X1 - 1, 2.6) for y in _spread(Y0 + 1, Y1 - 1, 2.6)]
            colours = [RED, BLUE, GREEN, YELLOW]
            for i, (x, y) in enumerate(spots):
                b = (x - 0.95, x + 0.95, y - 0.95, y + 0.95)
                if not put(b):
                    continue
                mat = colours[(i + int(x0)) % 4]
                if i % 4 == 3:
                    flat(f, [(x - 0.9, y - 0.9), (x + 0.9, y - 0.9), (x + 0.9, y + 0.9), (x - 0.9, y + 0.9)], z + 0.03, mat)
                    for k in range(4):
                        u, v, g = x + rnd.uniform(-0.6, 0.6), y + rnd.uniform(-0.6, 0.6), rnd.uniform(0.12, 0.25)
                        span(f, (u - g, u + g), (v - g, v + g), (z + 0.03, z + 0.03 + g * 1.5), colours[(i + k + 1) % 4])
                else:
                    table(x, y, 1.1, 1.1, 0.5, 'M_Plaster_Cream', mat)
                    span(self.a, (x - 0.55, x + 0.55), (y - 0.55, y + 0.55), (z, z + 0.5), None, True)
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        chair(x - dx * 0.75, y - dy * 0.75, dx, dy, 0.28, mat, 'child')
            for name in ('x0', 'x1', 'y0', 'y1'):
                ln = frame(name)[2]
                if name in r['glass']:
                    continue
                for t in _spread(-ln / 2 + 1.0, ln / 2 - 1.0, 1.5):
                    b = on(name, t - 0.6, t + 0.6, 0.42, 0.75)
                    if put(b):
                        slab(name, t - 0.6, t + 0.6, 0.42, 0.75, 0, 0.8, WHITE, True)
                        for k in (-0.38, 0, 0.38):
                            slab(name, t + k - 0.16, t + k + 0.16, 0.74, 0.78, 0.42, 0.72, colours[int(abs(t * 10 + k * 5)) % 4])
        elif kind == 'canteen':
            for x in _spread(X0 + 1.3, X1 - 1.3, 3.0):
                for y in _spread(Y0 + 1.0, Y1 - 1.0, 2.5):
                    if put((x - 0.95, x + 0.95, y - 0.95, y + 0.95)):
                        h = 0.5 if self.small else 0.74
                        table(x, y, 1.8, 0.8, h, 'M_Plaster_Cream')
                        span(self.a, (x - 0.9, x + 0.9), (y - 0.4, y + 0.4), (z, z + h), None, True)
                        for k in (-0.6, 0, 0.6):
                            for d in (-1, 1):
                                chair(x + k, y - d * 0.62, 0, d, 0.28 if self.small else 0.44, self.accent, 'eater')
        elif kind == 'kitchen':
            for name in ('x0', 'x1', 'y0', 'y1'):
                ln = frame(name)[2]
                for t in _spread(-ln / 2 + 1.1, ln / 2 - 1.1, 1.25):
                    if put(on(name, t - 0.6, t + 0.6, 0.42, 1.05)):
                        slab(name, t - 0.6, t + 0.6, 0.42, 1.05, 0, 0.9, 'M_Paint_Silver', True)
                        if int(abs(t) * 3) % 2:
                            slab(name, t - 0.5, t + 0.5, 0.5, 1.0, 0.9, 0.94, BLACK)
        elif kind == 'office':
            for x in _spread(X0 + 1.2, X1 - 1.2, 2.9):
                for y in _spread(Y0 + 1.2, Y1 - 1.2, 3.0):
                    if put((x - 0.85, x + 0.85, y - 1.1, y + 1.1)):
                        table(x, y, 1.6, 0.8, 0.74, WOOD)
                        span(self.a, (x - 0.8, x + 0.8), (y - 0.4, y + 0.4), (z, z + 0.74), None, True)
                        span(f, (x - 0.27, x + 0.27), (y - 0.02, y + 0.02), (z + 0.84, z + 1.16), BLACK)
                        chair(x, y - 0.7, 0, 1, 0.46, BLACK, 'clerk')
                        self.thing('Plant_Small', x + 0.62, y + 0.2, 0, -1, z + 0.74)
                        chair(x, y + 0.75, 0, -1, 0.46, self.accent, 'visitor')
            self.shelves(r, frame, on, put, slab, 1.9)
        elif kind == 'library':
            for x in _spread(X0 + 1.4, X1 - 1.4, 3.2):
                for y in _spread(Y0 + 1.6, Y1 - 1.6, 2.8):
                    if put((x - 1.0, x + 1.0, y - 1.0, y + 1.0)):
                        table(x, y, 1.6, 0.9, 0.74, WOOD)
                        span(self.a, (x - 0.8, x + 0.8), (y - 0.45, y + 0.45), (z, z + 0.74), None, True)
                        for k in (-0.4, 0.4):
                            for d in (-1, 1):
                                chair(x + k, y - d * 0.72, 0, d, 0.44, PLY, 'reader')
            self.shelves(r, frame, on, put, slab, 2.0)
        elif kind == 'store':
            self.shelves(r, frame, on, put, slab, 2.0)
        elif kind == 'wc':
            name = min(((sum(1 for d in r['doors'] if d[0] == n), -frame(n)[2], n) for n in ('x0', 'x1', 'y0', 'y1')))[2]
            ln = frame(name)[2]
            t = -ln / 2 + 0.95
            while t < ln / 2 - 0.9:
                if put(on(name, t - 0.45, t + 0.45, 0.42, 1.75)):
                    slab(name, t - 0.5, t - 0.46, 0.4, 1.75, 0.12, 2.0, self.accent, True)
                    slab(name, t + 0.46, t + 0.5, 0.4, 1.75, 0.12, 2.0, self.accent, True)
                    slab(name, t - 0.18, t + 0.18, 0.42, 1.0, 0, 0.42, WHITE, True)
                    slab(name, t - 0.42, t + 0.42, 1.71, 1.75, 0.15, 1.95, 'M_Plaster_Cream', True)
                t += 1.0
            opp = {'x0': 'x1', 'x1': 'x0', 'y0': 'y1', 'y1': 'y0'}[name]
            for t in _spread(-ln / 2 + 0.9, ln / 2 - 0.9, 0.9):
                if put(on(opp, t - 0.3, t + 0.3, 0.42, 0.85)):
                    slab(opp, t - 0.28, t + 0.28, 0.4, 0.82, 0.72, 0.86, WHITE, True)
        elif kind == 'gym':
            p, d, width, depth = frame(blank)
            for name in (blank, {'x0': 'x1', 'x1': 'x0', 'y0': 'y1', 'y1': 'y0'}[blank]):
                w = max(1.0, r['h'] - 3.9)
                slab(name, -0.9, 0.9, 0.95, 1.0, 2.9, 3.95, WHITE)
                slab(name, -0.05, 0.05, 0.4, 0.95, 3.2, 3.3, GREY)
                c = frame(name)[0](0, 1.25)
                f.tube([(c[0] + 0.23 * math.cos(i * math.pi / 6), c[1] + 0.23 * math.sin(i * math.pi / 6), z + 3.05) for i in range(12)], 0.012, RED, seg=4, closed=True)
                del w
            for sgn in (-1, 1):  # the lines
                q0, q1 = on(blank, sgn * (width / 2 - 1.3) - 0.025, sgn * (width / 2 - 1.3) + 0.025, 1.0, depth - 1.0), None
                flat(f, [(q0[0], q0[2]), (q0[1], q0[2]), (q0[1], q0[3]), (q0[0], q0[3])], z + 0.012, WHITE)
                del q1
            for s in (1.0, depth / 2, depth - 1.0):
                q0 = on(blank, -width / 2 + 1.3, width / 2 - 1.3, s - 0.025, s + 0.025)
                flat(f, [(q0[0], q0[2]), (q0[1], q0[2]), (q0[1], q0[3]), (q0[0], q0[3])], z + 0.012, WHITE)
            c = p(0, depth / 2)
            f.tube([(c[0] + 1.8 * math.cos(i * math.pi / 14), c[1] + 1.8 * math.sin(i * math.pi / 14), z + 0.008) for i in range(28)], 0.012, WHITE, seg=4, closed=True)
            for name in ('x0', 'x1', 'y0', 'y1'):  # wall bars and benches along the long sides
                ln = frame(name)[2]
                if name == blank or ln < depth - 0.1:
                    continue
                for t in _spread(-ln / 2 + 2.0, ln / 2 - 2.0, 2.6):
                    if put(on(name, t - 1.0, t + 1.0, 0.42, 0.85)):
                        if name == min(n for n in ('x0', 'x1', 'y0', 'y1') if abs(frame(n)[2] - ln) < 0.01):
                            for k in range(10):
                                slab(name, t - 0.95, t + 0.95, 0.44, 0.48, 0.25 + k * 0.24, 0.29 + k * 0.24, WOOD)
                            for k in (-0.95, 0, 0.95):
                                slab(name, t + k - 0.03, t + k + 0.03, 0.38, 0.44, 0, 2.6, WOOD)
                        else:
                            slab(name, t - 1.0, t + 1.0, 0.45, 0.75, 0.4, 0.44, WOOD, True)
                            for k in (-0.8, 0.8):
                                slab(name, t + k - 0.03, t + k + 0.03, 0.48, 0.72, 0, 0.4, GREY)
        elif kind == 'hall':
            stairs = [q['box'] for q in self.rooms if q['kind'] in ('stair', 'steps') and q['level'] == r['level']]
            if min(x1 - x0, y1 - y0) > 2.9:  # a plant in the corners that are free
                for x, y in ((X0 + 0.4, Y0 + 0.4), (X1 - 0.4, Y1 - 0.4), (X0 + 0.4, Y1 - 0.4), (X1 - 0.4, Y0 + 0.4)):
                    if any(q[0] - 2.2 < x < q[1] + 2.2 and q[2] - 2.2 < y < q[3] + 2.2 for q in stairs):
                        continue
                    if put((x - 0.35, x + 0.35, y - 0.35, y + 0.35)):
                        self.thing('Plant', x, y, 0, -1, z)
                        span(self.a, (x - 0.22, x + 0.22), (y - 0.22, y + 0.22), (z, z + 0.45), None, True)
            for name in ('x0', 'x1', 'y0', 'y1'):
                ln = frame(name)[2]
                if min(x1 - x0, y1 - y0) < 2.9 or name not in r['glass']:
                    continue
                for t in _spread(-ln / 2 + 1.5, ln / 2 - 1.5, 5.0):
                    if put(on(name, t - 0.9, t + 0.9, 0.42, 0.86)):
                        slab(name, t - 0.9, t + 0.9, 0.44, 0.84, 0.4, 0.45, self.accent, True)
                        for k in (-0.7, 0.7):
                            slab(name, t + k - 0.04, t + k + 0.04, 0.48, 0.8, 0, 0.4, GREY)

    def shelves(self, r, frame, on, put, slab, high):
        for name in ('x0', 'x1', 'y0', 'y1'):
            if name in r['glass'] and r['kind'] != 'store':
                continue
            ln = frame(name)[2]
            for t in _spread(-ln / 2 + 0.9, ln / 2 - 0.9, 1.05):
                if put(on(name, t - 0.5, t + 0.5, 0.42, 0.78)):
                    slab(name, t - 0.5, t + 0.5, 0.4, 0.44, 0, high, WOOD, True)
                    for e in (-0.5, 0.47):
                        slab(name, t + e, t + e + 0.03, 0.42, 0.78, 0, high, WOOD)
                    k = 0.05
                    while k < high:
                        slab(name, t - 0.5, t + 0.5, 0.42, 0.78, k, k + 0.03, WOOD)
                        if r['kind'] != 'office' or int(k * 10) % 3:
                            slab(name, t - 0.46, t + 0.3, 0.5, 0.72, k + 0.03, k + 0.27, self.rnd.choice((RED, BLUE, GREEN, 'M_Plaster_Cream', 'M_Paint_Maroon')))
                        k += 0.4

    # ---- check ----
    def closed_rooms(self, step=0.2, body=0.22):
        """Rooms one cannot walk into from the entrances: a flood over the floors, on a grid, among the solid shapes."""
        import numpy as np
        x0, x1 = min(r['box'][0] for r in self.rooms) - 1, max(r['box'][1] for r in self.rooms) + 1
        y0, y1 = min(r['box'][2] for r in self.rooms) - 1, max(r['box'][3] for r in self.rooms) + 1
        nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
        boxes = []
        for c in self.a.ucx[:self.solids]:
            if isinstance(c, tuple):
                (w, d, h), (x, y, z) = c
                boxes.append((x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - h / 2, z + h / 2))
            else:
                lo, hi = [min(p[k] for p in c) for k in range(3)], [max(p[k] for p in c) for k in range(3)]
                boxes.append((lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        walk = [r for r in self.rooms if r['kind'] != 'shut']
        grids, start = {}, []
        for i, r in enumerate(walk):
            zs = r['z'] if r['kind'] != 'steps' else None
            g = np.zeros((nx, ny), bool)
            b = r['box']
            g[int((b[0] - x0) / step):int((b[1] - x0) / step) + 1, int((b[2] - y0) / step):int((b[3] - y0) / step) + 1] = True
            if zs is not None and r['kind'] != 'stair':
                for q in boxes:
                    if q[5] > zs + 0.35 and q[4] < zs + 1.7 and q[1] > b[0] - 1 and q[0] < b[1] + 1 and q[3] > b[2] - 1 and q[2] < b[3] + 1:
                        i0, i1 = math.ceil((q[0] - body - x0) / step), math.floor((q[1] + body - x0) / step)
                        j0, j1 = math.ceil((q[2] - body - y0) / step), math.floor((q[3] + body - y0) / step)
                        g[max(0, i0):i1 + 1, max(0, j0):j1 + 1] = False
            grids[i] = g
        seen = {i: np.zeros((nx, ny), bool) for i in grids}
        for u, v in self.entries:
            for i, r in enumerate(walk):
                b = r['box']
                if r['z'] < 3 and b[0] - 0.4 < u < b[1] + 0.4 and b[2] - 0.4 < -v < b[3] + 0.4:
                    for di in range(-4, 5):
                        for dj in range(-4, 5):
                            p = (int((u - x0) / step) + di, int((-v - y0) / step) + dj)
                            if 0 <= p[0] < nx and 0 <= p[1] < ny and grids[i][p]:
                                start.append((i, *p))

        def linked(i, j):
            a, b = walk[i], walk[j]
            if a['kind'] == b['kind'] == 'stair' and abs(a['level'] - b['level']) == 1 and self.over(a, b):
                return True
            for p, q in ((a, b), (b, a)):
                if p['kind'] == 'stair':
                    if p.get('side') is None or p['level'] != q['level']:
                        return False
                if p['kind'] == 'steps':
                    return p['level'] == q['level'] and min(abs(q['z'] - p['z']), abs(q['z'] - p['z1'])) < 0.05
            return a['level'] == b['level'] and abs(a['z'] - b['z']) < 0.05
        near = {i: [j for j in grids if j != i and linked(i, j) and min(walk[i]['box'][1], walk[j]['box'][1]) - max(walk[i]['box'][0], walk[j]['box'][0]) > -0.1
                    and min(walk[i]['box'][3], walk[j]['box'][3]) - max(walk[i]['box'][2], walk[j]['box'][2]) > -0.1] for i in grids}
        todo = []
        for s in start:
            if not seen[s[0]][s[1:]]:
                seen[s[0]][s[1:]] = True
                todo.append(s)
        while todo:
            i, a, b = todo.pop()
            for c in [i] + near[i]:
                for p in ((a, b), (a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= p[0] < nx and 0 <= p[1] < ny and grids[c][p] and not seen[c][p]:
                        seen[c][p] = True
                        todo.append((c, *p))
        return [(r['kind'], r['level'], tuple(round(v, 1) for v in r['r'])) for i, r in enumerate(walk) if seen[i].sum() * step * step < 1.0]


def _spread(a, b, step):
    if b < a:
        return []
    n = int((b - a) / step + 1e-6)
    return [(a + b) / 2 + (i - n / 2) * step for i in range(n + 1)]
