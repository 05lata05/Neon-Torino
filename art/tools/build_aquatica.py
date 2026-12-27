"""Aquatica, the municipal pool "Galileo Ferraris", corso Galileo Ferraris 290 (A7): both pools, to walk through. From the repository root:
    blender --background --python art/tools/build_aquatica.py      (-- View [View]: only those pictures; -- none: only the files)

Real data (art/refs/Aquatica/STUDY.md): outline from OpenStreetMap (way 106487528) and Arpa Piemonte (heights: 10 m the covered pool, 3 to 4 m
the rest), pools of 50 x 25 m and 36 x 21 m from the managers' page, the roof of the big pool that opens, its wooden arches, the ends of glass over
white tiles with the lettering, the yellow air ducts, the painted waves, cream edge and grey tiles, blue starting blocks from photographs that
were looked at and never copied; position of the pools, skylight and fence from the aerial photo and OpenStreetMap.
Invented, because no photograph shows it: the whole outside towards the street, the entrance, plan and furniture of every room, the covered pool
apart from its size (its frames follow those of the big one), the passage between the pools, number of the arches (ten), the place of the small
pool for babies (under the skylight), sauna and weights room (both exist, not where), all heights but the two of Arpa. The roof is shown open, as in
summer; the folded cover lies on the first bay. No logo of the club, no coat of arms.

Frame: x to the right of who enters (north), y inwards (west), z = 0 the street; pivot on the front.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_art as nt  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from pool_parts import (BLUE, BULB, CONC, CREAM, DARK, DECK, GREEN, PAINT, PLASTER, ROOF, SKY, STEEL, TIMBER, WHITE, WOOD,  # noqa: E402
                        Place, arc, arc_z, place, run)

NAME = 'SM_Aquatica'
FRAME = (471.2, 686.0), (0.8975, 0.441)
ALONG = (FRAME[1][1], -FRAME[1][0])
F = 0.15
OUT, GREY = 'M_Plaster_Cream', 'M_Plaster_Grey'
# the big pool: building, water, arches
BX0, BX1, BY0, BY1 = 32.2, 91.6, 0.6, 34.6
P50 = (37.9, 87.9, 5.6, 30.6)
AY0, AY1, RISE = 1.3, 33.9, 8.7
ARCHES = [BX0 + 0.35 + (BX1 - BX0 - 0.7) * k / 9 for k in range(10)]
# the covered pool
HX0, HX1, HY0, HY1 = -21.9, 25.2, 5.4, 30.2
P36 = (-16.6, 19.4, 7.4, 28.4)
STRIP = 3.7  # top of the low parts


def world(x, y):
    (cx, cy), f = FRAME
    return cx + ALONG[0] * x - f[0] * y, cy + ALONG[1] * x - f[1] * y


def tympanum(a, x, z):
    """Glass in a green grid between the tiled wall and the arch."""
    top = arc_z(AY0, AY1, F, RISE)
    n = 34
    for i in range(1, n):
        y = AY0 + (AY1 - AY0) * i / n
        if top(y) - 0.8 > z:
            a.box((0.08, 0.07, top(y) - 0.8 - z), (x, y, (top(y) - 0.8 + z) / 2), GREEN)
    k = z
    while k < F + RISE - 0.9:
        ys = [AY0 + (AY1 - AY0) * i / 400 for i in range(401)]
        ys = [y for y in ys if top(y) - 0.7 > k]
        a.box((0.09, ys[-1] - ys[0], 0.07), (x, (ys[0] + ys[-1]) / 2, k), GREEN)
        k += 0.85


def big_pool(a):
    a.floor(BX0 - 0.15, BX1 + 0.15, BY0 - 0.15, BY1 + 0.15, F, DECK, [P50])
    a.basin(*P50, F, lanes=10, axis='x', blocks=1, corner=(0, 0))
    for x in (46, 62, 80):
        a.ladder(x, P50[2], F, (0, 1))
        a.ladder(x, P50[3], F, (0, -1))
    a.wall((BX0, BY0), (BX0, BY1), 0, F + 3.3, WHITE, [(6.9, 8.9, F, F + 2.2, 'open')])
    a.wall((BX1, BY0), (BX1, BY1), 0, F + 3.3, WHITE)
    for x, s in ((BX0, 1), (BX1, -1)):
        tympanum(a, x, F + 3.3)
        a.collide((0.3, 26, 6), (x, 17.6, F + 6.3))
    text(a, 'PISCINA GALILEO FERRARIS', 0.6, (BX1 - 0.17, 17.6, F + 2.45), (-1, 0, 0), BLUE)
    a.box((0.12, 3.6, 0.95), (BX1 - 0.22, 17.6, F + 3.75), 'M_Paint_Black')  # scoreboard
    # street side: closed wall; stadium side: low wall, painted waves, blue band
    a.wall((BX0, BY0), (BX1, BY0), 0, F + 2.6, OUT, back=WHITE)
    a.wall((BX0, BY1), (BX1, BY1), 0, F + 2.9, WHITE, back=OUT)
    y = BY1 - 0.17
    n = 120
    a.box((BX1 - BX0 - 0.6, 0.02, 1.2), ((BX0 + BX1) / 2, y, F + 1.75), 'M_Paint_White')
    a.box((BX1 - BX0 - 0.6, 0.05, 0.45), ((BX0 + BX1) / 2, y, F + 2.62), SKY)
    for mat, base, high, long, d in ((SKY, 1.55, 0.3, 4.1, 0.02), (BLUE, 1.35, 0.22, 2.7, 0.03), ('M_Paint_Teal', 1.2, 0.12, 6.0, 0.04)):
        for i in range(n):
            x0, x1 = (BX0 + 0.3 + (BX1 - BX0 - 0.6) * k / n for k in (i, i + 1))
            z0, z1 = (F + base + high * (1 + math.sin(x * 6.283 / long + base * 9)) for x in (x0, x1))
            a.quad([(x0, y - d, F + 1.16), (x1, y - d, F + 1.16), (x1, y - d, z1), (x0, y - d, z0)], mat)
    # arches, purlins, cables, the folded cover on the first bay
    for x in ARCHES:
        a.arch(x, AY0, AY1, F, RISE)
    f = arc(AY0, AY1, F, RISE)
    for k in range(1, 10):
        y, z, ny, nz = f(k / 10)
        a.beam((ARCHES[0], y - ny * 0.35, z - nz * 0.35), (ARCHES[-1], y - ny * 0.35, z - nz * 0.35), 0.12, 0.26)
    for i in (2, 6):
        for k in range(2, 8, 2):
            p, q = f(k / 10), f((k + 2) / 10)
            for u, v in ((p, q), (q, p)):
                a.tube([(ARCHES[i], u[0] - u[2] * 0.3, u[1] - u[3] * 0.3), (ARCHES[i + 1], v[0] - v[2] * 0.3, v[1] - v[3] * 0.3)], 0.015, STEEL, seg=4)
    m = 20
    for i in range(m):
        p, q = f(0.06 + 0.88 * i / m), f(0.06 + 0.88 * (i + 1) / m)
        a.quad([(ARCHES[0], p[0], p[1] + 0.05), (ARCHES[1], p[0], p[1] + 0.05), (ARCHES[1], q[0], q[1] + 0.05), (ARCHES[0], q[0], q[1] + 0.05)], 'M_Cloth_Beige', both=True)
    for k in range(4):
        pts = [f(0.06 + 0.88 * i / 24) for i in range(25)]
        a.tube([(ARCHES[1] + 0.2 + 0.32 * k, p[0] + p[2] * 0.2, p[1] + p[3] * 0.2) for p in pts], 0.17, 'M_Cloth_Beige', seg=6)
    # air ducts, lamps
    for t, r in ((0.13, 0.42), (0.33, 0.5), (0.67, 0.5), (0.87, 0.42)):
        y, z, ny, nz = f(t)
        yy, zz = y - ny * 1.5, z - nz * 1.5
        a.cyl(r, 46.0, (62.5, yy, zz), 'M_Cloth_Beige', axis='x', seg=14)
        for x in ARCHES[1:-1]:
            a.tube([(x, y - ny * 0.9, z - nz * 0.9), (x, yy, zz)], 0.015, STEEL, seg=4)
    for i, x in enumerate(ARCHES[1:-1]):
        for t in (0.22, 0.42, 0.58, 0.78):
            y, z, ny, nz = f(t)
            a.bell(x, y - ny * 1.0, z - nz * 1.0 - 0.45)
        if i % 2:
            for t in (0.25, 0.75):
                y, z, ny, nz = f(t)
                a.lamp(x, y - ny, z - nz * 1.0 - 0.4, 70, 18, False)
    # things along the edge: water polo goals, benches, rescue rings, ropes on a reel
    for x in (52, 70):
        for s in (-1.5, 1.5):
            a.box((0.08, 0.08, 1.0), (x + s, BY1 - 1.5, F + 0.5), PAINT)
        a.box((3.0, 0.08, 0.08), (x, BY1 - 1.5, F + 1.0), PAINT).box((3.0, 0.7, 0.06), (x, BY1 - 1.2, F + 0.2), 'M_Paint_Red')
        a.collide((3.1, 0.8, 1.0), (x, BY1 - 1.2, F + 0.5))
    for x in (41, 57, 65, 81):
        a.bench(x - 1.1, x + 1.1, BY0 + 0.5, BY0 + 0.9, F)
    for x in (48, 60.5, 76):
        a.tube([(x + 0.3 * math.cos(t * 0.785), BY0 + 0.24, F + 1.6 + 0.3 * math.sin(t * 0.785)) for t in range(8)], 0.055, 'M_Paint_Red', seg=6, closed=True)


def hall(a):
    a.floor(HX0, HX1 + 0.15, HY0 - 0.15, HY1 + 0.15, F, DECK, [P36])
    a.basin(*P36, F, lanes=8, axis='x', blocks=-1, corner=(1, 0), ropes=[BLUE, 'M_Paint_White'])
    for x in (-8, 8):
        a.ladder(x, P36[2], F, (0, 1))
        a.ladder(x, P36[3], F, (0, -1))
    ridge, eave, ym = 9.9, 8.5, (HY0 + HY1) / 2
    door = [(20.6, 22.6, F, F + 2.2, 'open'), (3.2, 4.6, F, F + 2.2, 'open'), (39.9, 41.3, F, F + 2.2, 'open')]
    high = [(0.6 + 5.9 * k, 5.6 + 5.9 * k, 4.6, 7.9, 'dark') for k in range(8) if 5.6 + 5.9 * k < 47]
    a.wall((HX0, HY0), (HX1, HY0), 0, eave, OUT, door + high, back=PLASTER, low=(F + 3.0, WHITE))
    a.wall((HX1, HY1), (HX0, HY1), 0, eave, OUT, [(24.0, 26.0, F, F + 2.2, 'open')] + high, back=PLASTER, low=(F + 3.0, WHITE))
    a.wall((HX1, HY0), (HX1, HY1), 0, eave, OUT, [(2.1, 4.1, F, F + 2.2, 'open'), (1.5, 23.3, 3.9, 8.0, 'grid')], back=PLASTER, low=(F + 3.0, WHITE))
    a.wall((HX0, HY1), (HX0, HY0), 0, eave, OUT, [(8.0, 10.0, F, F + 2.2, 'open'), (3.0, 21.8, 4.9, 7.6, 'dark')], back=PLASTER, low=(F + 3.0, WHITE))
    for x in (HX0, HX1):
        a.prism([(HY0 - 0.15, eave), (HY1 + 0.15, eave), (ym, ridge)], 0.3, OUT, axis='x', at=(x, 0, 0))
    for s in (-1, 1):
        y = ym + s * (HY1 - HY0 + 1.2) / 2
        a.quad([(HX0 - 0.5, ym, ridge + 0.25), (HX1 + 0.5, ym, ridge + 0.25), (HX1 + 0.5, y, eave + 0.22), (HX0 - 0.5, y, eave + 0.22)][::-s], ROOF)
        a.quad([(HX0 - 0.5, ym, ridge), (HX1 + 0.5, ym, ridge), (HX1 + 0.5, y, eave - 0.03), (HX0 - 0.5, y, eave - 0.03)][::s], TIMBER)
        a.box((HX1 - HX0 + 1.0, 0.08, 0.42), ((HX0 + HX1) / 2, y, eave + 0.05), STEEL)
        for x in (HX0 - 0.5, HX1 + 0.5):
            a.quad([(x, ym, ridge - 0.1), (x, y, eave - 0.13), (x, y, eave + 0.24), (x, ym, ridge + 0.27)], STEEL, both=True)
    for k in range(9):  # frames on round columns
        x = HX0 + 0.35 + (HX1 - HX0 - 0.7) * k / 8
        for s in (-1, 1):
            y = ym + s * 11.75
            a.beam((x, y + s * 0.2, eave - 0.05), (x, ym, ridge - 0.03), 0.24, 1.0)
            if k != 4 and (k, s) != (7, -1):  # there the doors are
                a.cyl(0.26, eave - 1.0 - F, (x, y + s * 0.42, (eave - 1.0 + F) / 2), CONC, seg=14)
                a.collide((0.46, 0.46, eave - 1), (x, y + s * 0.42, F + (eave - 1) / 2))
            else:
                a.beam((x, y - s * 0.4, 7.6), (x, y + s * 0.2, 6.0), 0.24, 0.5)
        if 0 < k < 8:
            for y in (ym - 5.5, ym + 5.5):
                a.bell(x, y, 7.6)
                if k % 2:
                    a.lamp(x, y, 7.6, 75, 17, False)
    for y in (HY0 + 2.6, HY1 - 2.6):
        a.cyl(0.42, 42, (1.6, y, 6.7), 'M_Cloth_Beige', axis='x', seg=14)
    for x, y in ((-20, 12), (-20, 24), (23.6, 14), (23.6, 24)):
        a.bench(x - 0.2, x + 0.2, y - 1.1, y + 1.1, F)
    for k in range(2):  # springboards at the deep end
        y = 14.5 + 6.5 * k
        a.block(20.2, 21.6, y - 0.3, y + 0.3, F, F + 0.75, CREAM)
        a.box((3.6, 0.5, 0.06), (20.0, y, F + 0.86), SKY)
        a.collide((3.6, 0.5, 0.1), (20.0, y, F + 0.84))


def rooms(a):
    """The low parts: entrance and changing rooms on the street, weights room at the back, small pool and sauna at the south end."""
    z1 = STRIP
    y0, y1 = -3.7, HY0 - 0.15
    # entrance side
    a.floor(-21.9, 14.6, y0 - 0.15, y1, F, DECK)
    a.floor(14.6, 25.2, -1.45, y1, F, DECK)
    win = [(1.2 + 3.0 * k, 3.4 + 3.0 * k, 2.2, 3.1, 'dark') for k in range(4)]
    a.wall((-21.9, y0), (-6.0, y0), 0, z1, OUT, win, back=PLASTER, low=(0.5, 'M_Luserna_Stone'))
    a.wall((-6.0, y0), (6.0, y0), 0, z1, OUT, [(0.4, 4.2, F, 2.9, 'dark'), (4.5, 7.5, F, 2.6, 'open'), (7.8, 11.6, F, 2.9, 'dark')], back=PLASTER)
    a.wall((6.0, y0), (14.6, y0), 0, z1, OUT, win[:2], back=PLASTER, low=(0.5, 'M_Luserna_Stone'))
    a.wall((14.6, y0), (14.6, -1.3), 0, z1, OUT, back=PLASTER)
    a.wall((14.6, -1.3), (25.2, -1.3), 0, z1, OUT, win[:3], back=PLASTER, low=(0.5, 'M_Luserna_Stone'))
    a.wall((25.2, -1.3), (25.2, y1), 0, z1, OUT, back=PLASTER)
    for p0, p1, q0, q1 in ((-21.9, 14.75, y0 - 0.15, y1), (14.75, 25.35, -1.45, y1)):
        a.block(p0, p1, q0, q1, z1, z1 + 0.2, PLASTER)
        a.box((p1 - p0, q1 - q0, 0.04), ((p0 + p1) / 2, (q0 + q1) / 2, z1 + 0.22), ROOF)
    a.box((36.65, 0.12, 0.5), (-3.57, y0 - 0.2, z1 + 0.1), BLUE).box((10.6, 0.12, 0.5), (20.0, -1.5, z1 + 0.1), BLUE)
    text(a, 'PISCINA GALILEO FERRARIS', 0.62, (0, y0 - 0.95, 3.32), (0, -1, 0), 'M_Paint_White')
    a.box((13.0, 0.1, 0.9), (0, y0 - 0.88, 3.32), BLUE).box((13.0, 1.4, 0.12), (0, y0 - 0.55, 2.83), STEEL)  # canopy
    a.block(-6.2, 6.2, y0 - 2.0, y0 - 0.1, -0.1, 0.07, 'M_Luserna_Stone')
    # partitions
    a.wall((-6.0, y0), (-6.0, y1), F, z1, PLASTER, [(3.6, 5.0, F, F + 2.15, 'open')], t=0.15)
    a.wall((6.0, y0), (6.0, y1), F, z1, PLASTER, [(3.6, 5.0, F, F + 2.15, 'open')], t=0.15)
    for s in (-1, 1):
        a.wall((s * 15.4, y0 if s < 0 else -1.3), (s * 15.4, y1), F, z1, WHITE, [((4.0 if s < 0 else 1.6), (5.4 if s < 0 else 3.0), F, F + 2.15, 'open')], t=0.15)
        text(a, 'DONNE' if s < 0 else 'UOMINI', 0.26, (s * 5.9, 0.6, F + 2.45), (-s, 0, 0), BLUE)
        # changing room: lockers on both long walls, benches with hooks in the middle
        x0, x1 = sorted((s * 6.6, s * 14.6))
        a.lockers(x0, x1, y0 + 0.2, y0 + 0.7, F, 'y+')
        a.lockers(x0, x1, y1 - 0.75, y1 - 0.25, F, 'y-')
        for y in (-1.7, 2.9):
            a.bench(x0 + 1.2, x1 - 1.0, y - 0.2, y + 0.2, F)
        a.lamp(s * 8.4, 0.6, z1, 20, 8)
        a.lamp(s * 12.8, 0.6, z1, 20, 8)
        # showers
        xa, xb = (-21.4, -15.8) if s < 0 else (15.8, 24.7)
        a.showers(xa + (0.0 if s < 0 else 0.4), xb, y0 + 0.16 if s < 0 else -1.14, F, 1, 5 if s < 0 else 7)
        a.lamp((xa + xb) / 2, 1.6, z1, 22, 9)
    # entrance hall
    a.counter(2.4, 5.2, 0.6, 1.3, F)
    a.box((2.6, 0.06, 1.3), (3.9, y1 - 0.06, F + 1.9), SKY)
    for x in (-4.9, -3.5):
        a.box((0.5, 0.5, 0.05), (x, -2.4, F + 0.45), SKY).box((0.4, 0.4, 0.43), (x, -2.4, F + 0.22), STEEL)
        a.collide((0.5, 0.5, 0.5), (x, -2.4, F + 0.25))
    a.block(-5.8, -5.2, 3.0, 4.4, F, F + 1.9, 'M_Paint_Red')  # drinks machine
    a.box((0.02, 1.1, 1.1), (-5.18, 3.7, F + 1.3), DARK)
    for x in (-1.6, 0, 1.6):  # turnstiles
        a.block(x - 0.08, x + 0.08, 2.7, 3.5, F, F + 1.0, STEEL)
    a.lamp(-2.5, -0.5, z1, 24, 9)
    a.lamp(2.8, 2.4, z1, 24, 9)
    # back: weights room
    y2, y3 = HY1 + 0.15, 35.75
    a.floor(HX0, HX1, y2, y3, F, 'M_Rubber_Play')
    a.wall((HX1, y3), (HX0, y3), 0, z1, OUT, [(2 + 5.0 * k, 5 + 5.0 * k, 1.9, 3.1, 'dark') for k in range(9)], back=PLASTER)
    for x, p, q in ((HX0, y3, y2), (HX1, y2, y3)):
        a.wall((x, p), (x, q), 0, z1, OUT, back=PLASTER)
    a.block(HX0 - 0.15, HX1 + 0.15, y2, y3 + 0.15, z1, z1 + 0.2, PLASTER)
    a.box((HX1 - HX0 + 0.3, y3 - y2 + 0.15, 0.04), ((HX0 + HX1) / 2, (y2 + y3) / 2 + 0.07, z1 + 0.22), ROOF)
    for k in range(6):
        x = -18.5 + 7.6 * k
        a.lamp(x, 33.0, z1, 20, 8)
        a.block(x - 0.9, x + 0.9, 34.0, 34.5, F + 0.38, F + 0.5, 'M_Paint_Black')  # bench and bar
        a.box((0.08, 0.4, 0.4), (x, 34.25, F + 0.2), STEEL)
        for s in (-0.55, 0.55):
            a.box((0.06, 0.06, 1.1), (x + s, 34.9, F + 0.55), STEEL)
        a.cyl(0.015, 1.9, (x, 34.9, F + 1.12), STEEL, axis='x', seg=6)
        for s in (-0.8, 0.8):
            a.cyl(0.2, 0.1, (x + s, 34.9, F + 1.12), 'M_Rubber_Black', axis='x', seg=12)
    # south end: small pool under the skylight, sauna, a room of the club
    x0, x1, yb = -40.05, HX0 - 0.15, 29.55
    small = (-32.2, -24.2, 19.0, 26.0)
    a.floor(x0, x1, -5.8, yb, F, DECK, [small])
    a.floor(-33.8, -28.1, -9.5, -5.8, F, DECK)
    a.basin(*small, F, depth=0.8, corner=(1, 0), exit_width=1.6)
    a.wall((x0, yb), (x0, -5.8), 0, z1, OUT, [(2 + 4.4 * k, 4.6 + 4.4 * k, 1.9, 3.1, 'dark') for k in range(7)], back=PLASTER)
    a.wall((x0, -5.8), (-33.8, -5.8), 0, z1, OUT, back=PLASTER)
    a.wall((-33.8, -5.8), (-33.8, -9.5), 0, z1, OUT, back=PLASTER)
    a.wall((-33.8, -9.5), (-28.1, -9.5), 0, z1, OUT, [(1.6, 4.1, F, 2.5, 'dark')], back=PLASTER)
    a.wall((-28.1, -9.5), (-28.1, -3.7), 0, z1, OUT, back=PLASTER)
    a.wall((-28.1, -3.7), (-21.9, -3.7), 0, z1, OUT, [(1.4, 4.4, 1.9, 3.1, 'dark')], back=PLASTER)
    a.wall((-21.9, y1), (-21.9, y0), 0, z1, PLASTER, t=0.2)
    a.wall((x1, yb), (x0, yb), 0, z1, OUT, back=PLASTER)
    for p0, p1, q0, q1 in ((x0, x1, -3.7, 11.0), (x0, x1, 25.4, yb), (x0, -26.0, 11.0, 25.4), (-24.6, x1, 11.0, 25.4), (x0, -28.1, -5.9, -3.7), (-33.9, -28.0, -9.6, -5.9)):
        a.block(p0, p1, q0, q1, z1, z1 + 0.2, PLASTER)
        a.box((p1 - p0, q1 - q0, 0.04), ((p0 + p1) / 2, (q0 + q1) / 2, z1 + 0.22), ROOF)
    a.box((1.5, 14.5, 0.1), (-25.3, 18.2, z1 + 0.35), 'M_Polycarbonate')
    a.wall((x0, 14.0), (x1, 14.0), F, z1, WHITE, [(8.0, 9.6, F, F + 2.15, 'open')], t=0.15)
    a.wall((-33.0, 5.0), (x1, 5.0), F, z1, PLASTER, [(5.0, 6.4, F, F + 2.15, 'open')], t=0.15)
    a.wall((-33.0, 14.0), (-33.0, 5.0), F, z1, PLASTER, [(3.4, 5.0, F, F + 2.15, 'open')], t=0.15)
    # sauna in the corner: a cabin of wood with its bench
    a.wall((-39.8, 8.0), (-36.0, 8.0), F, F + 2.4, TIMBER, t=0.12)
    a.wall((-36.0, 8.0), (-36.0, 13.9), F, F + 2.4, TIMBER, [(2.2, 3.4, F, F + 2.0, 'open')], t=0.12)
    a.block(-39.8, -36.0, 8.0, 13.9, F + 2.4, F + 2.5, TIMBER)
    a.block(-39.85, -39.0, 8.1, 13.85, F, F + 0.45, TIMBER)
    a.block(-37.0, -36.5, 13.2, 13.8, F, F + 0.8, STEEL)
    a.lamp(-37.8, 11, F + 2.35, 6, 4, False)
    for x, y in ((-28, 9.5), (-36.5, 2), (-27, 0.5), (-28.5, 16.5), (-37.5, 21), (-28.5, 28), (-31, -7.4)):
        a.lamp(x, y, z1, 20, 9)
    a.block(-26.0, -24.0, 1.0, 1.9, F, F + 0.75, TIMBER)  # desk, shelves with cups
    a.block(-27.9, -22.6, 4.45, 4.9, F, F + 1.9, TIMBER)
    for k in range(9):
        a.lathe([(0.05, 0), (0.02, 0.05), (0.02, 0.12), (0.09, 0.2), (0.1, 0.32)], (-27.5 + 0.55 * k, 4.6, F + 1.9), 'M_Mosaic_Gold', seg=8)
    a.bench(-39.6, -39.2, -3.5, 3.0, F)
    for k, m in enumerate(('M_Paint_Red', 'M_GTT_Yellow', 'M_Paint_Green', BLUE)):
        a.box((1.0, 0.08, 1.5), (-38.6 + 1.15 * k, yb - 0.35, F + 0.78), m, rot=(-8, 0, 0))  # floats


def link(a):
    """The low passage between the two pools."""
    x0, x1 = HX1 + 0.15, BX0 - 0.15
    a.floor(x0, x1, 0.45, 34.75, F, DECK)
    a.wall((x0, 0.6), (x1, 0.6), 0, 2.8, OUT, back=WHITE)
    a.wall((x1, 34.6), (x0, 34.6), 0, 2.8, OUT, back=WHITE)
    a.wall((x0, 0.6), (x0, 5.2), 0, 2.8, WHITE, t=0.15)
    a.wall((x1, 14.0), (x0, 14.0), F, 2.8, WHITE, [(2.6, 4.0, F, F + 2.15, 'open')], t=0.15)
    a.block(x0, x1, 0.45, 34.75, 2.8, 2.95, PLASTER)
    a.box((x1 - x0, 34.3, 0.04), ((x0 + x1) / 2, 17.6, 2.97), ROOF)
    a.showers(x0 + 0.5, x1 - 0.5, 0.77, F, 1, 4)
    for k, m in enumerate((BLUE, 'M_Paint_Red', 'M_GTT_Yellow', BLUE)):  # store: reels of lane ropes, floats
        y = 18.5 + 3.6 * k
        a.cyl(0.55, 1.5, (x0 + 1.4, y, F + 0.75), m, axis='x', seg=14)
        a.collide((1.6, 1.1, 1.3), (x0 + 1.4, y, F + 0.65))
    a.lamp(28.7, 7.5, 2.8, 18, 8)
    a.lamp(28.7, 22, 2.8, 18, 9)
    a.lamp(28.7, 31, 2.8, 14, 7)


def outside(a):
    """Railing on the street with its four gates, bicycle racks, benches."""
    y = -27.7
    x = -20.0
    for g0, g1 in ((16.2, 19.8), (30.1, 34.6), (42.7, 45.8), (50.9, 54.4), (83.2, 83.2)):
        a.rail_fence(x, g0, y)
        if g1 > g0:
            for p, s in ((g0, 1), (g1, -1)):  # leaves open inwards
                a.box((0.05, 1.6, 0.05), (p, y + 0.85, 0.2), GREEN).box((0.05, 1.6, 0.05), (p, y + 0.85, 1.85), GREEN)
                for k in range(9):
                    a.cyl(0.011, 1.7, (p, y + 0.1 + 0.19 * k, 1.0), GREEN, seg=4, cap=False)
        x = g1
    for x in (-14.0, 9.5):
        a.bench(x - 1.0, x + 1.0, -6.4, -5.9, 0)
    for k in range(6):
        x = 21.0 + 0.8 * k
        a.tube([(x, -24.6, 0), (x, -24.6, 0.75), (x, -23.8, 0.75), (x, -23.8, 0)], 0.022, STEEL, seg=6)
    a.collide((4.4, 0.9, 0.8), (23, -24.2, 0.4))


def build():
    a = Place(NAME, 'Landmarks', 90000)
    big_pool(a)
    hall(a)
    rooms(a)
    link(a)
    outside(a)
    return a


def ways():
    r, tall = 0.3, 1.8
    return {
        'street, gate, entrance hall': (r, tall, 0.0, [(18, -31), (18, -20), (0, -11), (0, -3), (0, 0.6), (-0.8, 1.6), (-0.8, 6.3)]),
        'women, showers, covered pool': (r, tall, F, [(0, 0.6), (-7.2, 0.6), (-14.6, 0.6), (-16.6, 1.0), (-18.0, 3.4), (-18.0, 6.3), (-19.4, 6.4), (-19.4, 29.0), (21.8, 29.3)]),
        'men, showers, covered pool': (r, tall, F, [(0, -0.4), (5.6, 0.0), (6.0, 0.6), (7.2, 0.6), (14.4, 1.0), (17.0, 1.0), (18.7, 3.6), (18.7, 6.4), (22.4, 6.6), (22.4, 29)]),
        'round the covered pool': (r, tall, F, [(-19.4, 6.4), (-9, 6.5), (-0.8, 6.5), (18, 6.5)]),
        'out of the covered pool': (r, tall, F - 1.13, [(0, 18), (14, 11), (15.5, 8.5), (18.9, 8.5), (20.4, 8.5)]),
        'passage, big pool all round': (r, tall, F, [(22.4, 8.5), (28.5, 8.5), (35.0, 8.5), (35.2, 3.4), (62, 3.4), (89.8, 3.4), (89.9, 31.8), (62, 31.9), (35.2, 31.9), (35.0, 8.5)]),
        'out of the big pool': (r, tall, F - 1.13, [(60, 18), (42, 6.7), (38.4, 6.7), (36.8, 6.7)]),
        'store': (r, tall, F, [(28.7, 8.5), (28.7, 15.2), (30.4, 17), (30.4, 33)]),
        'weights room': (r, tall, F, [(0.2, 29.3), (0.2, 32), (-20.5, 32), (0.2, 32), (24, 32)]),
        'small pool, sauna, club': (r, tall, F, [(-19.4, 21.2), (-23.2, 21.2), (-23.2, 17), (-31.3, 16.2), (-31.3, 12.6), (-31.6, 9.8), (-34.4, 9.8), (-35.2, 10.8), (-37.6, 10.8)]),
        'club rooms': (r, tall, F, [(-31.6, 9.8), (-27.3, 9.6), (-27.3, 6.0), (-27.3, 9.6), (-31.6, 9.8), (-34.4, 9.8), (-34.4, 3), (-31, 0), (-31, -8), (-31, 0), (-24.4, -1.5)]),
        'round the small pool': (r, tall, F, [(-23.2, 17), (-33.5, 17), (-33.5, 28), (-23.1, 28), (-23.1, 17)]),
    }


VIEWS = {  # target, eye, lens
    'Front': ((0, 0, 3), (4, -26, 1.8), 22),
    'Corner': ((10, 10, 3), (-30, -34, 9), 26),
    'Above': ((30, 14, 0), (46, -62, 58), 28),
    'Big_Pool': ((70, 22, 3.5), (34.6, 3.2, 1.9), 15),
    'Big_Pool_End': ((91, 18, 4), (48, 11, 2.6), 22),
    'Hall': ((0, 20, 3.2), (24.2, 6.4, 2.0), 15),
    'Entrance': ((1, 4, 1.4), (-4.4, -3.0, 1.9), 17),
    'Changing': ((14, 0, 1.2), (6.6, 1.6, 1.9), 17),
    'Small_Pool': ((-30, 24, 0.6), (-22.8, 15.2, 2.0), 17),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    a = build()
    ring = [(-32.2, 7.4), (37.9, 7.4), (37.9, 5.6), (87.9, 5.6), (87.9, 30.6), (-32.2, 30.6)]
    run(args, a, ways(), [(-60, 110, -60, -3.6)], VIEWS, 'Aquatica',
        lambda: place(NAME, FRAME, world, 'Aquatica', ['aquatica'], ring, [(-40.6, -10), (92.2, -10), (92.2, 36.2), (-40.6, 36.2)], a.lamps, [((0, -8), 6.0)]))


if __name__ == '__main__':
    main()
