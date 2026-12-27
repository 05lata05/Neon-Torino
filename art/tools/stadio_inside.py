"""Inside of the west stand of the Stadio Olimpico Grande Torino (A5): SM_Stadio_Inside, built by build_stadium.py.

Sources, only looked at: thesis of the Politecnico di Torino, webthesis.biblio.polito.it/22223 (chapter 5: section and
plan of the stadium; "the original rooms are finished in white granite at the base and red plaster above, with large
windows"; on the ground floor the rooms of athletes, referees, staff, medical visits and plant, along a central corridor
with doors on both sides; flights of stairs and lifts to the other floors; steel stairs to the upper stands); a
case history of TP-Link (changing rooms, flash interviews, press conference room); names of the stands from the thesis.
Invented details: which room is behind which door and its size, all the furniture, the tunnel's place (in the middle of the west side), the
stairs to the second tier, colours of floors. Left out: first floor (offices, restaurant), boxes, lifts that work, the rest of the ring.
No clubs' badges, no sponsors, no names of players.

Frame of build_stadium.py: x east, y north, pivot in the middle of the pitch. Rooms are given as (t, f): t = segment of
the ring (36 = the middle of the west side), f = fraction of the way from the pitch side (0) to the outside (1).
"""
import math

import bpy

import build_pala_inalpi as pala
import nt_art as nt
from build_san_marino_11 import text
from build_stadium import DOOR, INNER, N, OUTER, STAIR, TUNNEL
from nt_art import Asset

NAME = 'SM_Stadio_Inside'
F, H = 0.12, 3.2  # floor, ceiling
IN, C0, C1, OUT = 0.375, 0.61, 0.69, 0.92  # rooms towards the pitch, corridor, rooms towards the street
T0, T1 = 31, 42
GRANITE, RED, WHITE, WOOD = 'M_Marble_White', 'M_Plaster_Red', 'M_Paint_White', 'M_Wood_Bench'
STEEL, BLACK, LIGHT, CONCRETE, TILES = 'M_Metal_Grey', 'M_Metal_Black', 'M_Light_White', 'M_Concrete_Stadium', 'M_Marble_White'
LAMPS = []


def P(t, f, z=0.0):
    i = int(t) if t < T1 + 1 else T1
    m = t - i
    a, b = [[INNER[k % N][c] * (1 - f) + OUTER[k % N][c] * f for c in (0, 1)] for k in (i, i + 1)]
    return a[0] + (b[0] - a[0]) * m, a[1] + (b[1] - a[1]) * m, z


class Room(Asset):
    def slab(self, p, q, z0, z1, thick, mat, hard=False, both=None):
        """Upright slab from p to q [x, y]; `both`: another material on the side to the right."""
        n = math.dist(p[:2], q[:2])
        if n < 0.02 or z1 - z0 < 0.01:
            return
        d = ((q[0] - p[0]) / n, (q[1] - p[1]) / n)
        self.box((n, thick, z1 - z0), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2), mat, rot=(0, 0, math.degrees(math.atan2(d[1], d[0]))))
        if hard:
            self.collide_hull([(e[0] - d[1] * s, e[1] + d[0] * s, z) for e in (p, q) for s in (-thick / 2, thick / 2) for z in (z0, z1)])

    def wall(self, a, b, doors=(), z1=H, thick=0.16, dado=GRANITE, mat=RED):
        """Wall from a to b [t, f], granite below and red plaster above; doors: [share of the length, half width]."""
        p, q = P(*a), P(*b)
        n = math.dist(p, q)
        at = lambda u: (p[0] + (q[0] - p[0]) * u / n, p[1] + (q[1] - p[1]) * u / n)  # noqa: E731
        u = 0.0
        for share, half in sorted(doors) + [(None, 0)]:
            v = n if share is None else share * n - half
            if v - u > 0.02:
                self.slab(at(u), at(v), F, 1.3, thick + 0.04, dado)
                self.slab(at(u), at(v), 1.3, z1, thick, mat)
                self.slab(at(u), at(v), 1.3, 1.36, thick + 0.07, BLACK)
                w0, w1 = at(u), at(v)
                d = ((q[0] - p[0]) / n * 0, 0)
                self.collide_hull([(e[0] - (q[1] - p[1]) / n * s + d[0], e[1] + (q[0] - p[0]) / n * s, z) for e in (w0, w1) for s in (-0.1, 0.1) for z in (0, z1)])
            if share is not None:
                w = share * n + half
                self.slab(at(v), at(w), 2.25, z1, thick, mat)
                for e in (v, w - 0.08):
                    self.slab(at(e), at(e + 0.08), F, 2.25, thick + 0.08, WHITE)
                self.slab(at(v), at(w), 2.2, 2.28, thick + 0.08, WHITE)
                u = w

    def floor(self, t0, t1, f0, f1, mat, z=F, under=None):
        n = max(1, math.ceil(t1 - 1e-6) - math.floor(t0 + 1e-6))
        cuts = [t0] + [math.floor(t0 + 1e-6) + k for k in range(1, n)] + [t1]
        self.grid([[P(t, f0, z) for t in cuts], [P(t, f1, z) for t in cuts]], mat, flip=under is not None, smooth=False)

    def spot(self, t, f, turn=0):
        """Local frame in metres: u along the ring, v towards the pitch; returns box and point makers."""
        o, e = P(t, f), P(t + 0.01, f)
        g = math.atan2(e[1] - o[1], e[0] - o[0]) + math.radians(turn)
        c, s = math.cos(g), math.sin(g)

        def pt(u, v, z=0.0):
            return o[0] + c * u - s * v, o[1] + s * u + c * v, F + z

        def put(u0, u1, v0, v1, z0, z1, mat, hard=False, **kw):
            self.box((abs(u1 - u0), abs(v1 - v0), z1 - z0), pt((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2), mat, rot=(0, 0, math.degrees(g)), **kw)
            if hard:
                self.collide_hull([pt(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)])
        return put, pt, (c, s)


def sign(a, words, t, f, z, size, facing, mat=WHITE):
    """Letters on a wall; facing: 'pitch', 'street' or [dx, dy]."""
    o = P(t, f, z)
    n = math.hypot(*(P(t, 1)[k] - P(t, 0)[k] for k in (0, 1)))
    d = [(P(t, 1)[k] - P(t, 0)[k]) / n for k in (0, 1)]
    s = 1 if facing == 'street' else -1
    text(a, words, size, o, (d[0] * s, d[1] * s, 0) if isinstance(facing, str) else (*facing, 0), mat, smooth=2)


def lamp(a, t, f, cd=45, reach=9, long=1.3):
    put, pt, _ = a.spot(t, f)
    put(-long / 2, long / 2, -0.14, 0.14, H - F - 0.09, H - F - 0.03, LIGHT)
    LAMPS.append((*pt(0, 0, H - F - 0.35), cd, reach))


def shell(a):
    for t0 in range(T0, T1):
        a.floor(t0, t0 + 1, C0, C1, 'M_Mosaic_Marble')
        a.floor(t0, t0 + 1, IN if t0 != TUNNEL else 0.0, C0, 'M_Mosaic_Marble')
        a.floor(t0, t0 + 1, C1, OUT + 0.02, 'M_Mosaic_Marble')
        a.collide_hull([P(t, f, z) for t in (t0, t0 + 1) for f in (IN if t0 != TUNNEL else -0.02, 0.96 if t0 == DOOR else OUT) for z in (-0.2, F)])
        if t0 != STAIR:
            a.floor(t0, t0 + 1, C1, OUT, WHITE, H, True)
        a.floor(t0, t0 + 1, IN, C1, WHITE, H, True)
        door = {31: 0.5, 32: 0.5, 34: 0.25, 37: 0.75, 39: 0.6, 40: 0.6}.get(t0)
        a.wall((t0, C0), (t0 + 1, C0), [(0.5, 1.5)] if t0 == TUNNEL else [(door, 0.55)] if door else [])
        door = {31: 0.5, 33: 0.5, 38: 0.5, 40: 0.3, 41: 0.27}.get(t0)
        if t0 != DOOR:
            a.wall((t0, C1), (t0 + 1, C1), [(door, 0.55 if t0 != 33 else 0.8)] if door else [])
            a.wall((t0, OUT), (t0 + 1, OUT))
        if t0 not in (TUNNEL,):
            a.wall((t0, IN), (t0 + 1, IN))
        lamp(a, t0 + 0.5, (C0 + C1) / 2, 38, 8)
    for t, sides in ((T0, 'ico'), (32, 'io'), (33, 'i'), (35, 'i'), (36, 'io'), (37, 'o'), (39, 'io'), (40, 'io'), (41, 'io'), (T1, 'ico')):
        if 'i' in sides:
            a.wall((t, IN), (t, C0))
        if 'c' in sides:
            a.wall((t, C0), (t, C1))
        if 'o' in sides and t != 36:
            a.wall((t, C1), (t, OUT), z1=8.0 if t >= STAIR else H)
    a.wall((36, C1), (36, OUT))
    # names over the doors
    for t, name in ((31.5, 'SALA STAMPA'), (33.5, 'SALA CONFERENZE'), (38.5, 'INFERMERIA'), (40.3, 'UFFICIO GARA'), (41.27, 'SCALE  SECONDO ANELLO')):
        sign(a, name, t, C1 - 0.006, 2.55, 0.2, 'pitch')
    for t, name in ((31.5, 'IMPIANTI'), (32.5, 'INTERVISTE'), (34.25, 'SPOGLIATOIO A'), (37.75, 'SPOGLIATOIO B'), (39.6, 'ARBITRI'), (40.6, 'MAGAZZINO')):
        sign(a, name, t, C0 + 0.006, 2.55, 0.2, 'street')
    sign(a, 'CAMPO', 35.5, C0 + 0.006, 2.75, 0.34, 'street')


def tunnel(a):
    t0, t1 = TUNNEL + 0.02, TUNNEL + 0.98
    top = 2.75
    for t in (t0, t1):
        for f0, f1 in ((0.0, 0.05), (0.05, 0.18), (0.18, C0)):
            z = 1.0 if f0 == 0 else top + 0.7 if f0 < 0.1 else top + 0.05
            a.slab(P(t, f0), P(t, f1), F, 1.3 if f0 else 1.0, 0.2, GRANITE)
            if f0:
                a.slab(P(t, f0), P(t, f1), 1.3, z, 0.16, RED)
            a.collide_hull([P(t + s, f, zz) for s in (-0.03, 0.03) for f in (f0, f1) for zz in (0, z)])
    a.floor(t0, t1, 0.18, C0, WHITE, top, True)
    a.collide_hull([P(t, f, z) for t in (t0, t1) for f in (0.17, 0.19) for z in (top, 3.5)])
    a.slab(P(t0, 0.18), P(t1, 0.18), top, 3.5, 0.2, RED)
    text(a, 'STADIO OLIMPICO GRANDE TORINO', 0.2, P(35.5, 0.176, 3.1), (1, 0, 0), WHITE, smooth=2)
    put, pt, _ = a.spot(35.5, 0.0)  # green carpet to the pitch
    a.quad([P(35.25, 0.0, F + 0.006), P(35.75, 0.0, F + 0.006), P(35.75, C0, F + 0.006), P(35.25, C0, F + 0.006)], 'M_Paint_Green')
    for f in (0.24, 0.34, 0.44, 0.54):
        put, pt, _ = a.spot(35.5, f)
        put(-0.7, 0.7, -0.1, 0.1, top - F - 0.08, top - F - 0.02, LIGHT)
        LAMPS.append((*pt(0, 0, 2.2), 30, 7))
    for t in (29, STAIR):  # from the pitch up to the seats
        for k in range(6):
            f0, z = -0.055 + 0.0175 * k, 1.5 * (k + 1) / 6
            a.grid([[P2(t + m, f0, z) for m in (0.3, 0.7)], [P2(t + m, 0.053, z) for m in (0.3, 0.7)]], STEEL, smooth=False)
            a.grid([[P2(t + m, f0, z - 0.25) for m in (0.3, 0.7)], [P2(t + m, f0, z) for m in (0.3, 0.7)]], STEEL, smooth=False)
        a.collide_hull([P2(t + m, f, z) for m in (0.3, 0.7) for f, z in ((-0.062, 0), (0.06, 1.55), (0.06, 0))])
        for m0, m1 in ((0, 0.3), (0.7, 1)):
            a.collide_hull([P2(t + m, f, z) for m in (m0, m1) for f in (-0.004, 0.004) for z in (0, 2.3)])
            a.grid([[P2(t + m, 0, 0) for m in (m0, m1)], [P2(t + m, 0, 2.2) for m in (m0, m1)]], 'M_Glass_Dark', smooth=False)
        for m in (0.3, 0.7):
            a.tube([P2(t + m, -0.055, 0), P2(t + m, -0.055, 1.1), P2(t + m, 0.05, 2.5), P2(t + m, 0.05, 1.5)], 0.03, WHITE, seg=6)


def P2(t, f, z):
    i = int(t)
    m = t - i
    a, b = [[INNER[k % N][c] * (1 - f) + OUTER[k % N][c] * f for c in (0, 1)] for k in (i, i + 1)]
    return a[0] + (b[0] - a[0]) * m, a[1] + (b[1] - a[1]) * m, z


def stairs(a):
    """Steel stairs in two flights: along the corridor side up to the outer wall, then back under the seats to the gangway."""
    s = STAIR
    for t0, t1, f0, z0, f1, z1 in ((s + 0.04, s + 0.48, C1 + 0.02, F, 0.86, 3.4), (s + 0.52, s + 0.96, 0.86, 3.4, 0.44, 8.2)):
        n = round((z1 - z0) / 0.17)
        for k in range(n):
            g0, g1 = f0 + (f1 - f0) * k / n, f0 + (f1 - f0) * (k + 1) / n
            z = z0 + (z1 - z0) * (k + 1) / n
            a.grid([[P(t0, g0, z), P(t1, g0, z)], [P(t0, g1, z), P(t1, g1, z)]], CONCRETE, smooth=False, flip=f1 < f0)
            a.grid([[P(t0, g0, z - 0.17), P(t1, g0, z - 0.17)], [P(t0, g0, z), P(t1, g0, z)]], STEEL, smooth=False, flip=f1 < f0)
        a.quad([P(t0, f0, z0 - 0.1), P(t1, f0, z0 - 0.1), P(t1, f1, z1 - 0.12), P(t0, f1, z1 - 0.12)], STEEL, both=True)
        a.collide_hull([P(t, f, z) for t in (t0 - 0.03, t1 + 0.03) for f, z in ((f0, z0), (f1, z1), (f0, z0 - 0.25), (f1, z1 - 0.25))])
        for t in (t0, t1):
            a.tube([P(t, f0, z0 + 1.0), P(t, f1, z1 + 1.0)], 0.03, WHITE, seg=6)
            for k in range(0, n, 4):
                g = f0 + (f1 - f0) * k / n
                z = z0 + (z1 - z0) * k / n
                a.tube([P(t, g, z), P(t, g, z + 1.0)], 0.018, WHITE, seg=5)
    a.grid([[P(s + m, 0.86, 3.4) for m in (0.02, 0.98)], [P(s + m, OUT, 3.4) for m in (0.02, 0.98)]], CONCRETE, smooth=False)
    a.collide_hull([P(s + m, f, z) for m in (0, 1) for f in (0.86, OUT) for z in (3.1, 3.4)])
    # between the flights and on both sides: walls that follow the seats above
    a.collide_hull([P(s + m, f, z) for m in (0.49, 0.51) for f, z in ((C1 + 0.03, 0), (0.85, 0), (0.85, 4.4), (C1 + 0.03, 6.6))])
    a.quad([P(s + 0.5, C1, F), P(s + 0.5, 0.85, F), P(s + 0.5, 0.85, 3.4), P(s + 0.5, C1, 5.3)], WHITE, both=True)
    a.quad([P(s + 0.5, 0.455, 8.0), P(s + 0.5, C1, H), P(s + 0.5, C1, 6.3), P(s + 0.5, 0.455, 9.0)], RED, both=True)
    a.collide_hull([P(s + m, f, z) for m in (0.49, 0.51) for f, z in ((0.455, 7.8), (C1, H), (C1, 6.3), (0.455, 9.0))])
    for t in (s + 0.01, s + 0.99):
        line = [(0.44, 8.2, 8.8), (0.5, 7.4, 10.4), (C0, 6.1, 12.6), (C1, 5.2, 14.3), (OUT, H, 16.0)]
        for (g0, l0, h0), (g1, l1, h1) in zip(line, line[1:]):
            a.quad([P(t, g0, l0 - 0.3), P(t, g1, l1 - 0.3), P(t, g1, h1), P(t, g0, h0)], RED, both=True)
            a.collide_hull([P(t + k, g, z) for k in (-0.012, 0.012) for g, z in ((g0, l0 - 0.3), (g1, l1 - 0.3), (g1, h1), (g0, h0))])
        a.quad([P(t, 0.40, 8.2), P(t, 0.44, 8.2), P(t, 0.5, 10.4), P(t, 0.5, 11.3), P(t, 0.4, 9.1)], RED, both=True)
        a.collide_hull([P(t + k, g, z) for k in (-0.012, 0.012) for g, z in ((0.40, 8.0), (0.5, 8.0), (0.5, 11.3), (0.4, 9.1))])
    a.grid([[P(s + m, 0.4, 8.2) for m in (0, 1)], [P(s + m, 0.45, 8.2) for m in (0, 1)]], CONCRETE, smooth=False)
    a.collide_hull([P(s + m, f, z) for m in (0, 1) for f in (0.39, 0.445) for z in (7.9, 8.2)])
    a.collide_hull([P(s + m, f, z) for m in (0.02, 0.5) for f in (0.45, 0.46) for z in (8.0, 9.5)])
    a.slab(P(s + 0.02, 0.455), P(s + 0.5, 0.455), 8.0, 9.3, 0.1, RED)
    # wall over the lower flight's door, towards the corridor's ceiling
    a.quad([P(s, C1, H), P(s + 1, C1, H), P(s + 1, C1, 5.2), P(s, C1, 5.2)], RED, both=True)
    for f, m, z in ((0.8, 0.25, 5.8), (0.72, 0.75, 8.0), (0.52, 0.75, 9.3)):
        LAMPS.append((*P(s + m, f, z), 45, 9))
        a.box((0.5, 0.5, 0.06), P(s + m, f, z + 0.25), LIGHT)


def stall(put, u, back):
    """One player's place in a changing room, against the wall at v = back, seen from there."""
    s = 1 if back < 0 else -1
    put(u - 0.42, u + 0.42, back, back + s * 0.05, 0.1, 2.0, WOOD)
    for x in (-0.42, 0.39):
        put(u + x, u + x + 0.03, back, back + s * 0.5, 0.0, 2.0, WOOD)
    put(u - 0.42, u + 0.42, back, back + s * 0.52, 0.42, 0.48, 'M_Paint_Maroon')
    put(u - 0.42, u + 0.42, back, back + s * 0.45, 1.72, 1.75, WOOD)
    for x in (-0.15, 0.15):
        put(u + x - 0.012, u + x + 0.012, back + s * 0.05, back + s * 0.13, 1.5, 1.53, STEEL)


def changing_room(a, t0, t1, flip):
    """Stalls all round, a table for the massages, the coach's board; white tiles in the showers behind the partition."""
    mid = (t0 + t1) / 2
    a.floor(t0, t1, IN, C0, 'M_Floor_Resin', F + 0.004)
    put, pt, _ = a.spot(mid, (IN + C0) / 2)
    half = math.dist(P(t0, 0.49), P(t1, 0.49)) / 2 - 0.12
    v1 = (C0 - IN) * 35.2 / 2 - 0.12
    n = int((2 * half - 0.3) / 0.88)
    for i in range(n):
        stall(put, -n * 0.44 + 0.44 + 0.88 * i, v1)
    a.collide_hull([pt(u, v, z) for u in (-half, half) for v in (v1 - 0.52, v1) for z in (0, 2)])
    e = -1 if flip else 1  # the side with the showers
    x = e * (half - 2.3)
    put(x - 0.06, x + 0.06, -v1 + 1.6, v1 - 0.6, 0, 2.4, TILES, hard=True)
    for i in range(4):  # showers
        v = -v1 + 1.9 + 1.45 * i
        if v < v1 - 1.0:
            put(e * half - 0.02, e * half + 0.02, v - 0.65, v + 0.65, 0.0, 2.4, TILES)
            put(e * half - e * 0.35, e * half, v - 0.02, v + 0.02, 2.05, 2.09, STEEL)
            put(e * (half - 0.42), e * (half - 0.28), v - 0.07, v + 0.07, 2.0, 2.04, STEEL)
            put(e * (half - 0.06), e * half, v - 0.05, v + 0.05, 1.05, 1.2, STEEL)
    put(min(x, e * half), max(x, e * half), -v1 + 1.6, v1 - 0.55, 0.004, 0.012, TILES)
    # the other end: stalls on the side wall, board
    put2 = -e * half
    for i in range(5):
        v = -v1 + 1.6 + 0.88 * i
        d = 1 if put2 < 0 else -1
        put(put2, put2 + d * 0.05, v - 0.42, v + 0.42, 0.1, 2.0, WOOD)
        put(put2, put2 + d * 0.5, v - 0.42, v - 0.39, 0, 2.0, WOOD)
        put(put2, put2 + d * 0.52, v - 0.39, v + 0.42, 0.42, 0.48, 'M_Paint_Maroon')
        put(put2, put2 + d * 0.45, v - 0.39, v + 0.42, 1.72, 1.75, WOOD)
    a.collide_hull([pt(u, v, z) for u in (put2, put2 * 0.9) for v in (-v1 + 1.1, -v1 + 5.6) for z in (0, 2)])
    put(-0.95 - e, 0.95 - e, 0.1, 0.8, 0.62, 0.74, WHITE, hard=False, bevel=0.03)  # massage table
    for u in (-0.8 - e, 0.72 - e):
        for v in (0.16, 0.68):
            put(u, u + 0.06, v, v + 0.06, 0, 0.62, STEEL)
    a.collide_hull([pt(u, v, z) for u in (-0.95 - e, 0.95 - e) for v in (0.1, 0.8) for z in (0, 0.74)])
    u = x - e * 0.09  # board with a pitch drawn on it
    put(u - 0.02, u + 0.02, -0.9, 0.9, 1.0, 2.1, 'M_Paint_Green')
    for v0, v1_, z0, z1 in ((-0.82, 0.82, 1.06, 1.08), (-0.82, 0.82, 2.02, 2.04), (-0.82, -0.8, 1.06, 2.04), (0.8, 0.82, 1.06, 2.04), (-0.01, 0.01, 1.06, 2.04),
                             (-0.82, -0.5, 1.3, 1.32), (-0.82, -0.5, 1.78, 1.8), (0.5, 0.82, 1.3, 1.32), (0.5, 0.82, 1.78, 1.8)):
        put(u - 0.03, u + 0.03, v0, v1_, z0, z1, WHITE)
    for t in (t0 + (t1 - t0) * 0.27, t0 + (t1 - t0) * 0.73):
        lamp(a, t, 0.49, 60, 9)


def chair(put, u, v, mat='M_Paint_Maroon', s=1):
    put(u - 0.22, u + 0.22, v - 0.2, v + 0.2, 0.42, 0.47, mat)
    put(u - 0.22, u + 0.22, *sorted((v - s * 0.2, v - s * 0.24)), 0.5, 0.88, mat)
    for x in (-0.2, 0.17):
        put(u + x, u + x + 0.03, v - 0.22, v + 0.2, 0, 0.42, BLACK)


def rooms(a):
    # atrium: reception, showcases with cups, the history of the building on the wall
    put, pt, _ = a.spot(36.5, 0.86)
    put(1.5, 3.1, -1.2, -0.5, 0, 1.08, WOOD, hard=True, bevel=0.02)
    put(1.4, 3.2, -1.25, -0.4, 1.08, 1.13, GRANITE)
    chair(put, 2.3, -1.75)
    put, pt, _ = a.spot(36.5, 0.735)
    for e in (-1, 1):
        put(e * 2.5, e * 3.15, -1.2, 1.2, 0, 0.75, WOOD, hard=False)
        a.collide_hull([pt(u, v, z) for u in (e * 2.5, e * 3.15) for v in (-1.2, 1.2) for z in (0, 2)])
        for v in (-1.2, 1.17):
            for u in (e * 2.5, e * 3.12):
                put(min(u, u + e * 0.03), max(u, u + e * 0.03), v, v + 0.03, 0.75, 2.0, BLACK)
        put(e * 2.5, e * 3.15, -1.2, 1.2, 2.0, 2.05, BLACK)
        for i in range(3):
            c = pt(e * 2.85, -0.75 + 0.75 * i, 0.75)
            k = 1 + 0.25 * (i % 2)
            a.lathe([(0.12, 0), (0.12, 0.05), (0.03, 0.12), (0.03, 0.2), (0.13 * k, 0.36 * k), (0.15 * k, 0.5 * k), (0.12 * k, 0.5 * k)], c, 'M_Metal_Bronze' if i % 2 else 'M_Paint_Silver', seg=14)
    lamp(a, 36.5, 0.76, 70, 10)
    lamp(a, 36.5, 0.86, 70, 10)
    for s, t, lines in ((1, 36.014, ('STADIO OLIMPICO', 'GRANDE TORINO')), (-1, 36.986, ('1933', '1990', '2006'))):
        e0, e1 = P(round(t), 0.7), P(round(t), 0.9)
        d = ((e0[1] - e1[1]) / math.dist(e0, e1), (e1[0] - e0[0]) / math.dist(e0, e1))
        for k, w in enumerate(lines):
            text(a, w, 0.36, P(t, 0.82, 2.55 - 0.5 * k), (d[0] * s, d[1] * s, 0), WHITE, smooth=2)
    # the open door to the street
    for m0, m1 in ((0, 0.28), (0.72, 1)):
        a.slab(P(DOOR + m0, 0.93), P(DOOR + m1, 0.93), 0, 4.4, 0.16, WHITE, hard=True)
        a.slab(P(DOOR + m0, OUT), P(DOOR + m1, OUT), F, 1.3, 0.2, GRANITE)
        a.slab(P(DOOR + m0, OUT), P(DOOR + m1, OUT), 1.3, H, 0.16, RED)
    a.slab(P(DOOR + 0.28, 0.93), P(DOOR + 0.72, 0.93), 2.9, 4.4, 0.16, WHITE)
    a.slab(P(DOOR + 0.28, OUT), P(DOOR + 0.72, OUT), 2.9, H, 0.16, RED)
    sign(a, 'TRIBUNA', DOOR + 0.5, 0.9335, 3.6, 0.55, 'street', BLACK)
    for m in (0.28, 0.72):
        a.slab(P(DOOR + m, 0.90), P(DOOR + m, 0.95), F, 2.9, 0.08, BLACK)
        a.slab(P(DOOR + m, 0.95), P(DOOR + m, 0.99), F + 0.05, 2.85, 0.05, 'M_Glass_Dark')
    a.grid([[P(DOOR + m, 0.93, F) for m in (0.2, 0.8)], [P(DOOR + m, 0.96, F) for m in (0.2, 0.8)]], GRANITE, smooth=False)
    # press conferences: a table on a platform, rows of chairs
    put, pt, _ = a.spot(34.5, 0.805)
    end = math.dist(P(34.5, 0.805), P(36, 0.805)) - 0.1
    put(end - 1.9, end, -2.6, 2.6, 0, 0.2, WOOD, hard=True)
    put(end - 1.7, end - 1.1, -1.9, 1.9, 0.2, 0.95, 'M_Paint_Maroon', hard=True)
    put(end - 0.05, end, -2.4, 2.4, 0.4, 2.7, WHITE)
    for i in range(3):
        put(end - 0.75, end - 0.33, -1.5 + 1.3 * i, -1.06 + 1.3 * i, 0.62, 0.68, BLACK)
        put(end - 0.36, end - 0.31, -1.5 + 1.3 * i, -1.06 + 1.3 * i, 0.68, 1.15, BLACK)
        a.tube([pt(end - 1.3, -1.28 + 1.3 * i, 0.95), pt(end - 1.25, -1.28 + 1.3 * i, 1.2), pt(end - 1.1, -1.28 + 1.3 * i, 1.26)], 0.012, BLACK, seg=5)
    look = [pt(-1, 0)[k] - pt(0, 0)[k] for k in (0, 1)]
    text(a, 'STADIO OLIMPICO', 0.34, pt(end - 0.06, 0, 2.15), (*look, 0), RED, smooth=2)
    text(a, 'GRANDE TORINO', 0.34, pt(end - 0.06, 0, 1.7), (*look, 0), RED, smooth=2)
    for r in range(7):
        for k in range(8):
            v = -2.75 + 0.62 * k + (0.9 if k > 3 else 0)
            u = end - 3.6 - 0.95 * r
            put(u - 0.2, u + 0.2, v - 0.22, v + 0.22, 0.42, 0.47, 'M_Paint_Blue')
            put(u - 0.24, u - 0.2, v - 0.22, v + 0.22, 0.5, 0.88, 'M_Paint_Blue')
            put(u - 0.2, u + 0.2, v - 0.02, v + 0.02, 0, 0.42, BLACK)
        for v0, v1 in ((-3.0, -0.6), (0.4, 2.75)):
            a.collide_hull([pt(u + k, v, z) for k in (-0.24, 0.2) for v in (v0, v1) for z in (0, 0.88)])
    for t in (32.6, 34.0, 35.4):
        lamp(a, t, 0.805, 60, 9)
    # press room: desks with screens
    put, pt, _ = a.spot(31.5, 0.83)
    for v in (-1.6, 1.0):
        put(-3.2, 3.2, v, v + 0.65, 0.7, 0.75, WHITE, hard=False)
        a.collide_hull([pt(u, w, z) for u in (-3.2, 3.2) for w in (v, v + 0.65) for z in (0, 0.75)])
        for i in range(5):
            u = -2.6 + 1.3 * i
            put(u - 0.26, u + 0.26, v + 0.12, v + 0.15, 0.85, 1.2, BLACK)
            put(u - 0.03, u + 0.03, v + 0.1, v + 0.16, 0.75, 0.9, BLACK)
            chair(put, u, v + 1.0, 'M_Paint_Blue', s=-1)
    lamp(a, 31.5, 0.8, 60, 9)
    # first aid
    put, pt, _ = a.spot(38, 0.83)
    put(-2.9, -0.9, -1.6, -0.8, 0.0, 0.7, WHITE, hard=True, bevel=0.03)
    put(-2.9, -2.3, -1.6, -0.8, 0.7, 0.85, WHITE, bevel=0.03)
    put(1.2, 2.8, -2.4, -1.7, 0.72, 0.77, WOOD, hard=True)
    chair(put, 2.0, -1.2, s=-1)
    put(5.2, 6.0, -2.4, -2.0, 0, 2.0, WHITE, hard=True)
    for u0, u1, z0, z1 in ((5.5, 5.7, 1.2, 1.8), (5.3, 5.9, 1.4, 1.6)):
        put(u0, u1, -2.0, -1.97, z0, z1, 'M_Paint_Red')
    put(3.6, 5.0, -2.55, -2.45, 1.0, 1.7, LIGHT)
    lamp(a, 38, 0.8, 60, 9)
    # match office: a table for the meetings
    for f, t in ((0.82, 39.5),):
        put, pt, _ = a.spot(t, f)
        put(-1.7, 1.7, -0.6, 0.6, 0.71, 0.76, WOOD)
        a.collide_hull([pt(u, w, z) for u in (-1.7, 1.7) for w in (-0.6, 0.6) for z in (0, 0.76)])
        for u in (-1.5, 1.4):
            put(u, u + 0.1, -0.4, 0.4, 0, 0.71, BLACK)
        for i in range(4):
            chair(put, -1.2 + 0.8 * i, 0.95, s=-1)
            chair(put, -1.2 + 0.8 * i, -0.95, s=1)
        put(-2.6, 2.6, -2.95, -2.6, 0, 1.0, WHITE, hard=True)
    lamp(a, 39.5, 0.8, 60, 9)
    lamp(a, 40.5, 0.8, 50, 9)
    put, pt, _ = a.spot(40.5, 0.86)
    put(-2.6, 2.6, -0.3, 0.3, 0, 2.1, STEEL, hard=True)
    changing_room(a, 33, 35, True)
    changing_room(a, 36, 39, False)
    # interviews on the way out of the pitch
    put, pt, _ = a.spot(32.5, 0.46)
    put(-1.6, 1.6, 1.6, 1.7, 0, 2.4, WHITE, hard=True)
    look = [pt(0, -1)[k] - pt(0, 0)[k] for k in (0, 1)]
    text(a, 'STADIO OLIMPICO', 0.26, pt(0, 1.59, 1.95), (*look, 0), RED, smooth=2)
    text(a, 'GRANDE TORINO', 0.26, pt(0, 1.59, 1.6), (*look, 0), RED, smooth=2)
    for u in (-1.2, 1.2):  # lamps on tripods, a camera
        for g in (0, 120, 240):
            a.tube([pt(u + 0.4 * math.cos(math.radians(g)), -1.6 + 0.4 * math.sin(math.radians(g)), 0), pt(u, -1.6, 1.0)], 0.015, BLACK, seg=4)
        a.tube([pt(u, -1.6, 1.0), pt(u, -1.6, 1.9)], 0.018, BLACK, seg=5)
        put(u - 0.25, u + 0.25, -1.62, -1.52, 1.75, 2.1, BLACK)
        put(u - 0.22, u + 0.22, -1.52, -1.5, 1.78, 2.07, LIGHT)
    lamp(a, 32.5, 0.5, 60, 9)
    # referees
    put, pt, _ = a.spot(39.5, 0.49)
    for i in range(5):
        stall(put, -1.76 + 0.88 * i, 3.9)
    a.collide_hull([pt(u, v, z) for u in (-2.2, 2.2) for v in (3.38, 3.9) for z in (0, 2)])
    put(-0.8, 0.8, 0.2, 0.9, 0.7, 0.75, WHITE, hard=True)
    lamp(a, 39.5, 0.5, 50, 9)
    # store: nets with footballs, corner flags; plant room: boilers and pipes
    put, pt, _ = a.spot(40.5, 0.45)
    put(-2.2, 2.2, 1.2, 2.0, 0, 0.12, STEEL)
    for i in range(24):
        c = pt(-1.9 + 0.23 * (i % 12) + 0.1 * (i // 12) + 0.6 * ((i % 12) // 6), 1.4 + 0.24 * (i // 12), 0.23)
        a.lathe([(0, -0.11), (0.078, -0.078), (0.11, 0), (0.078, 0.078), (0, 0.11)], c, WHITE if i % 3 else 'M_GTT_Yellow', seg=8)
    for i in range(4):
        a.tube([pt(-2.3 + 0.12 * i, 2.6, 0), pt(-2.3 + 0.12 * i, 2.9, 1.6)], 0.015, 'M_GTT_Yellow', seg=5)
    lamp(a, 40.5, 0.5, 50, 9)
    put, pt, _ = a.spot(31.5, 0.47)
    for i in range(3):
        a.cyl(0.55, 1.9, pt(-1.9 + 1.7 * i, 1.5, 1.0), 'M_Paint_Silver', seg=18)
        a.tube([pt(-1.9 + 1.7 * i, 1.5, 1.95), pt(-1.9 + 1.7 * i, 1.5, 2.7), pt(2.6, 1.5, 2.7)], 0.07, 'M_Paint_Red' if i % 2 else 'M_Paint_Blue', seg=8)
        a.collide((1.1, 1.1, 2), pt(-1.9 + 1.7 * i, 1.5, 1.0))
    lamp(a, 31.5, 0.5, 50, 9)


def build():
    a = Room(NAME, 'Landmarks', 80000)
    LAMPS.clear()
    shell(a)
    tunnel(a)
    stairs(a)
    rooms(a)
    return a


def ways():
    m = 0.36
    xy = lambda *pts: [P(t, f)[:2] for t, f in pts]  # noqa: E731
    mid = (C0 + C1) / 2
    return {
        'street door, atrium, tunnel, pitch': (m, 1.8, F, xy((36.5, 0.955), (36.5, 0.66), (35.5, 0.65), (35.5, 0.3), (35.5, 0.0))),
        'corridor from end to end': (m, 1.8, F, xy((31.2, mid), (36, mid), (41.8, mid))),
        'home changing room': (m, 1.8, F, xy((34.25, mid), (34.25, 0.56), (34.1, 0.52))),
        'away changing room': (m, 1.8, F, xy((37.75, mid), (37.75, 0.56), (37.9, 0.52))),
        'press conference': (m, 1.8, F, xy((33.5, mid), (33.5, 0.72), (33.6, 0.803))),
        'press room': (m, 1.8, F, xy((31.5, mid), (31.5, 0.74))),
        'first aid': (m, 1.8, F, xy((38.5, mid), (38.5, 0.74), (38.2, 0.78))),
        'match office': (m, 1.8, F, xy((40.3, mid), (40.3, 0.76))),
        'referees': (m, 1.8, F, xy((39.6, mid), (39.6, 0.55))),
        'store': (m, 1.8, F, xy((40.6, mid), (40.6, 0.53))),
        'interviews': (m, 1.8, F, xy((32.5, mid), (32.5, 0.54))),
        'plant': (m, 1.8, F, xy((31.5, mid), (31.5, 0.57))),
        'stairs to the second tier': (m, 1.8, F, xy((41.27, mid), (41.27, 0.89), (41.74, 0.89), (41.74, 0.38))),
        'second tier, along and up': (m, 1.8, 8.2, xy((41.7, 0.38), (40.5, 0.38), (40.5, 0.6)))}


def check(models):
    pala.ROUTES, pala.HX, pala.HY = ways(), 1e3, 1e3
    print('   ways closed:', pala.check_routes(models))


def placement(old, at):
    old['landmarks'][NAME] = dict(at=at, front=[0, 1])
    old['props'][NAME] = dict(lights=[[round(at[0] + x, 2), round(at[1] - y, 2), round(z, 2), cd, reach] for x, y, z, cd, reach in LAMPS], instances={})


VIEWS = {  # target [t, f, z], eye, lens
    'Atrium': ((36.9, 0.9, 1.3), (36.1, 0.66, 1.8), 18), 'Corridor': ((40, 0.65, 1.5), (34, 0.65, 1.8), 20), 'Tunnel': ((35.5, 0.1, 1.5), (35.5, 0.64, 1.75), 20),
    'Changing_Room': ((33.4, 0.43, 1.0), (34.7, 0.585, 1.8), 16), 'Press': ((35.9, 0.8, 1.4), (33.0, 0.78, 1.9), 18), 'Stairs': ((41.6, 0.44, 8.6), (41.7, 0.8, 6.0), 18),
    'Tier': ((33, 0.0, 0), (41.6, 0.46, 10.6), 17), 'From_Pitch': ((35.5, 0.3, 3), (35.8, -0.45, 1.8), 22)}


def pictures(wanted, draft):
    nt.studio((0, 0, 3), (30, 0, 2), 20, sun=(48, 0, 48), ground=False)
    for x, y, z, cd, _r in LAMPS:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size, lit.color = cd * 2.2, 0.3, (1, 0.94, 0.85)
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not wanted or name in wanted:
            nt.camera(P(*target), P(*eye), lens)
            nt.render(nt.ART / 'renders' / 'A5_Stadio_{}.jpg'.format(name), (720, 480) if draft else (1200, 800), 12 if draft else 24)
