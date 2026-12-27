"""Torino Nuoto, via Filadelfia 232/5 (A7): pool hall and the low building along the street, to walk through. From the repository root:
    blender --background --python art/tools/build_torino_nuoto.py      (-- View [View]: only those pictures; -- none: only the files)

Real data (art/refs/Torino_Nuoto/STUDY.md): outlines and heights from OpenStreetMap and Arpa Piemonte (hall 6 m, building on the street 9 m, the
corner between them 8 m), rows of round skylights, white porch and paved yard from the aerial photo, place of the pool from
OpenStreetMap; from a photograph that was looked at and never copied: light blue tiles, red starting blocks with blue pads, blue ropes, white tiled wall
with a dashed band in red and blue, blue column, red brick, steel ladder.
Invented, because no photograph shows it: the fronts, all rooms and stairs, size of the pool (25 x 12.5 m, six lanes), what is on the upper
floor (a room for exercises), the furniture. The sign has only the name: no logo of the club.

Two models, because the building on the street is at an angle: SM_Torino_Nuoto (hall and corner; x to the right of who enters from the yard, west;
y inwards, south) and SM_Torino_Nuoto_Street (x along the street towards north, y from the street inwards). z = 0 the street.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_art as nt  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from pool_parts import (BLUE, CONC, DECK, PAINT, PLASTER, RED, ROOF, SKY, STEEL, TIMBER, WHITE, Place, place, run)  # noqa: E402

NAME, STREET = 'SM_Torino_Nuoto', 'SM_Torino_Nuoto_Street'
FRAME = (-877.5, 9.7), (0.0392, -0.9992)
S_FRAME = (-882.9, 55.0), (0.8948, 0.4465)
F, F1, OUT, BRICK, EDGE = 0.15, 3.9, 'M_Plaster_Grey', 'M_Brick_Turin', 'M_Tiles_Blue'
X0, X1, Y0, Y1 = 2.5, 38.1, 0.0, 24.4  # the hall
POOL = (5.6, 30.6, 5.4, 17.9)
LONG, WIDE = 45.7, 7.6  # the building on the street


def to_world(frame, x, y):
    (cx, cy), f = frame
    return cx + f[1] * x - f[0] * y, cy - f[0] * x - f[1] * y


def world(x, y):
    return to_world(FRAME, x, y)


def street_world(x, y):
    return to_world(S_FRAME, x, y)


def from_street(x, y):
    """A point of the street building in the frame of the hall."""
    (cx, cy), f = FRAME
    e, s = street_world(x, y)
    return (e - cx) * f[1] - (s - cy) * f[0], -(e - cx) * f[0] - (s - cy) * f[1]


def dashes(a, x0, x1, y, z, s):
    """The dashed band of the photograph: red tiles, then blue ones; s: side the wall looks to."""
    n = round((x1 - x0) / 0.3)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        a.box((0.2, 0.02, 0.13), (x, y + s * 0.012, z), RED if (i // 14) % 2 == 0 else BLUE)


def hall(a):
    a.floor(X0, X1, Y0, Y1, F, DECK, [POOL])
    a.basin(*POOL, F, lanes=6, axis='x', blocks=1, corner=(0, 0), edge=EDGE, body=RED, top=BLUE, ropes=[BLUE])
    a.ladder(14, POOL[2], F, (0, 1))
    a.ladder(22, POOL[3], F, (0, -1))
    a.ladder(29.6, POOL[2], F, (0, 1))
    high = [(1.5 + 4.2 * k, 5.1 + 4.2 * k, 3.3, 4.9, 'steel') for k in range(8)]
    a.wall((X0, Y0), (X1, Y0), 0, 6, OUT, high, back=WHITE)
    south = [(s, s + 4.0, 1.1, 3.6, 'steel') for s in (1.5, 6.1, 10.7, 15.3, 24.0, 28.8)] + [(20.6, 22.6, F, 2.6, 'open')]
    a.wall((X1, Y1), (X0, Y1), 0, 6, OUT, south, back=WHITE)
    a.wall((X1, Y0), (X1, Y1), 0, 6, OUT, [(3 + 6.6 * k, 7 + 6.6 * k, 3.3, 4.9, 'steel') for k in range(3)], back=BRICK)
    a.wall((X0, Y1), (X0, Y0), 0, 6, OUT, [(Y1 - 15.2, Y1 - 13.4, F, F + 2.2, 'open'), (Y1 - 8.0, Y1 - 3.0, 1.2, 2.9, 'steel')], back=BRICK)
    dashes(a, X0 + 0.4, X1 - 0.4, Y0 + 0.15, F + 2.75, 1)
    dashes(a, X0 + 0.4, X1 - 0.4, Y1 - 0.15, F + 4.1, -1)
    # roof with rows of round skylights, beams, blue columns
    a.block(X0 - 0.15, X1 + 0.15, Y0 - 0.15, Y1 + 0.15, 5.75, 6.0, PLASTER)
    a.box((X1 - X0 + 0.3, Y1 - Y0 + 0.3, 0.04), ((X0 + X1) / 2, (Y0 + Y1) / 2, 6.03), ROOF)
    for y in (Y0 - 0.1, Y1 + 0.1):
        a.box((X1 - X0 + 0.5, 0.2, 0.5), ((X0 + X1) / 2, y, 6.0), CONC)
    for x in (X0 - 0.1, X1 + 0.1):
        a.box((0.2, Y1 - Y0 + 0.5, 0.5), (x, (Y0 + Y1) / 2, 6.0), CONC)
    for i in range(12):
        for y in (4.4, 7.6, 10.4, 14.2, 17.0, 19.8):
            x = 4.6 + 2.9 * i
            a.lathe([(0.5, 0.0), (0.46, 0.2), (0.3, 0.36), (0.0, 0.42)], (x, y, 6.05), 'M_Polycarbonate', seg=10)
            a.cyl(0.5, 0.03, (x, y, 5.74), PAINT, seg=12).cyl(0.42, 0.03, (x, y, 5.725), 'M_Light_White', seg=12)
    for k in range(7):
        x = X0 + 2.9 + 5.0 * k
        a.box((0.35, Y1 - Y0 - 0.3, 0.7), (x + 0.6, (Y0 + Y1) / 2, 5.4), CONC)
        for y in (Y0 + 0.4, Y1 - 0.4):
            a.cyl(0.2, 5.05 - F, (x + 0.6, y, (5.05 + F) / 2), BLUE, seg=14)
            a.collide((0.36, 0.36, 5), (x + 0.6, y, 2.6))
    for x in (6, 15, 24, 33):
        for y in (6, 17):
            a.lamp(x, y, 5.4, 62, 15, False)
    for x in (8.8, 18.6, 34.6):
        a.bench(x - 1.1, x + 1.1, 0.9, 1.3, F)
    for y in (6, 11, 16):  # tiled seats at the head of the pool
        a.block(35.6, 37.9, y - 2, y + 2, F, F + 0.45, EDGE)
        a.block(36.7, 37.9, y - 2, y + 2, F + 0.45, F + 0.9, EDGE)
    for k, m in enumerate((RED, 'M_GTT_Yellow', BLUE)):
        a.cyl(0.5, 1.4, (33.5 + 1.7 * k, 23.2, F + 0.6), m, axis='x', seg=12)
    a.collide((5, 1.0, 1.1), (35.2, 23.2, F + 0.55))
    a.box((2.6, 0.06, 1.0), (27, Y1 - 0.2, F + 4.75), 'M_Paint_Black')


def corner(a):
    """The triangle between hall and street building: porch, foyer, passage of the swimmers."""
    p, q = from_street(LONG, WIDE), from_street(0, WIDE)

    def edge(y):  # x of the inner wall of the street building
        return p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
    y1 = p[1] + (X0 - 0.15 - p[0]) / (q[0] - p[0]) * (q[1] - p[1])
    x1 = X0 - 0.15
    ring = [(edge(0.3) + 0.0, 0.3), (x1, 0.3), (x1, y1)]
    for z0, z1, mat, hard in ((F - 0.18, F, DECK, True), (3.45, 3.6, PLASTER, True), (7.8, 8.0, ROOF, True)):
        for pts, z in ((ring, z1), (ring[::-1], z0)):
            a.quad([(x, y, z) for x, y in pts], mat)
        a.quad([(ring[0][0], 0.3, z0), (x1, 0.3, z0), (x1, 0.3, z1), (ring[0][0], 0.3, z1)], mat)
        a.collide_hull([(x, y, z) for x, y in ring for z in (z0, z1)])
    xa = edge(0.3)
    a.wall((xa, 0.3), (x1 + 0.15, 0.3), 0, 8, OUT, [(-xa - 1.5, -xa + 1.5, F, 2.7, 'open'), (-xa - 5.6, -xa - 1.8, F, 2.9, 'steel'),
                                                   (-xa - 6.0, -xa + 1.6, 4.6, 6.6, 'steel')], back=PLASTER, t=0.2)
    a.block(X0 - 0.15, X0 + 0.15, 0.2, y1, 6.0, 8.0, OUT)
    a.wall((edge(9.6) + 0.05, 9.6), (x1, 9.6), F, 3.45, WHITE, t=0.15)
    # porch
    for x in (-3.4, 3.4):
        for y in (-5.2, -0.6):
            a.cyl(0.07, 3.0, (x, y, 1.5), PAINT, seg=10).collide((0.14, 0.14, 3), (x, y, 1.5))
    n = 12
    for i in range(n):
        t0, t1 = (math.pi * k / n for k in (i, i + 1))
        x, u = -3.5 * math.cos(t0), -3.5 * math.cos(t1)
        z, w = 3.0 + 0.9 * math.sin(t0), 3.0 + 0.9 * math.sin(t1)
        a.quad([(x, -5.4, z), (u, -5.4, w), (u, 0.15, w), (x, 0.15, z)], PAINT, both=True)
    a.box((5.6, 0.1, 0.7), (0, -5.42, 3.25), BLUE)
    text(a, 'TORINO NUOTO', 0.46, (0, -5.49, 3.25), (0, -1, 0), PAINT)
    a.block(-3.4, 3.4, -5.4, 0.2, -0.1, 0.07, 'M_Luserna_Stone')
    # foyer
    a.counter(-0.4, 1.6, 6.6, 7.3, F)
    a.box((2.4, 0.05, 1.6), (0.9, 9.49, F + 1.7), SKY)
    text(a, 'TORINO NUOTO', 0.26, (0.9, 9.45, F + 1.8), (0, -1, 0), PAINT)
    a.block(1.7, 2.3, 1.2, 2.4, F, F + 1.9, BLUE)
    a.bench(1.8, 2.2, 3.2, 5.6, F)
    a.lamp(-2.2, 3.4, 3.45, 20, 8)
    a.lamp(0.4, 7.6, 3.45, 16, 7)
    a.lamp(0.2, 14.0, 3.45, 20, 8)
    a.showers(-1.2, 2.2, 9.68, F, 1, 3)
    # yard behind the building: the small shed of the aerial photo, benches
    a.block(29.5, 34.0, 28.5, 32.0, 0, 2.6, PAINT)
    a.box((4.7, 3.7, 0.1), (31.75, 30.25, 2.65), STEEL)
    for x in (10, 18):
        a.bench(x - 1, x + 1, 25.6, 26.0, 0)


def street(a):
    """The building on the street: changing rooms, fitness room and stairs; above, the room for exercises."""
    u = LONG
    a.floor(0.1, u - 0.1, 0.1, WIDE - 0.1, F, DECK)
    win = [(1.2 + 3.68 * k, 3.7 + 3.68 * k) for k in range(12)]
    a.wall((0, 0), (u, 0), 0, 9, OUT, [(p, q, 1.9, 3.0, 'dark') for p, q in win] + [(p, q, 4.9, 7.0, 'steel') for p, q in win], back=PLASTER)
    doors = [(1.4, 3.8, F, F + 2.4, 'open'), (12.0, 13.2, F, F + 2.15, 'open'), (15.0, 16.2, F, F + 2.15, 'open'), (39.0, 40.2, F, F + 2.15, 'open')]
    yard = [(u - 18.0 + 3.9 * k, u - 15.0 + 3.9 * k, 1.2, 3.0, 'steel') for k in range(2)]
    up = [(u - 18.0 + 3.9 * k, u - 15.0 + 3.9 * k, 4.9, 7.0, 'steel') for k in range(4)]
    a.wall((u, WIDE), (0, WIDE), 0, 9, OUT, doors + yard + up, back=PLASTER)
    text(a, 'TORINO NUOTO', 0.8, (u - 8.0, -0.18, 7.75), (0, -1, 0), BLUE)
    a.wall((u, 0), (u, WIDE), 0, 9, OUT, [(2.4, 5.2, 4.9, 7.0, 'steel')], back=PLASTER)
    a.wall((0, WIDE), (0, 0), 0, 9, OUT, [(2.4, 5.2, 4.9, 7.0, 'steel'), (2.4, 5.2, 1.2, 3.0, 'steel')], back=PLASTER)
    a.block(-0.2, u + 0.2, -0.2, WIDE + 0.2, 8.4, 8.6, PLASTER)
    a.box((u - 0.3, WIDE - 0.3, 0.04), (u / 2, WIDE / 2, 8.63), ROOF)
    for y in (-0.17, WIDE + 0.17):
        a.box((u + 0.5, 0.12, 0.35), (u / 2, y, 8.95), BLUE).box((u + 0.4, 0.06, 0.3), (u / 2, y, F1 - 0.1), CONC)
    # ground floor from the north: lobby, men (with the corridor along the street), women, fitness room, stairs
    top = F1 - 0.2
    a.wall((u - 4.2, 0), (u - 4.2, WIDE), F, top, WHITE, [(0.35, 1.55, F, F + 2.15, 'open'), (3.6, 4.9, F, F + 2.15, 'open')], t=0.15)
    a.wall((u - 13.6, 1.75), (u - 4.2, 1.75), F, top, WHITE, t=0.12)
    a.wall((u - 13.6, 0), (u - 13.6, WIDE), F, top, WHITE, [(0.35, 1.55, F, F + 2.15, 'open')], t=0.15)
    a.wall((u - 22.4, 0), (u - 22.4, WIDE), F, top, WHITE, t=0.2)
    text(a, 'UOMINI', 0.22, (u - 4.11, 4.25, F + 2.4), (1, 0, 0), BLUE)
    text(a, 'DONNE', 0.22, (u - 4.11, 0.95, F + 2.4), (1, 0, 0), RED)
    a.lockers(u - 11.2, u - 5.6, 1.85, 2.35, F, 'y+')
    a.lockers(u - 11.2, u - 5.6, WIDE - 0.65, WIDE - 0.15, F, 'y-')
    a.bench(u - 9.8, u - 6.8, 4.5, 4.9, F)
    a.showers(u - 13.4, u - 11.5, 1.83, F, 1, 2)
    a.lockers(u - 22.2, u - 16.8, WIDE - 0.65, WIDE - 0.15, F, 'y-')
    a.lockers(u - 21.8, u - 17.2, 0.15, 0.65, F, 'y+')
    a.bench(u - 21.0, u - 18.0, 3.6, 4.0, F)
    a.showers(u - 16.8, u - 15.2, 0.15, F, 1, 2)
    for x, y in ((u - 2.1, 3.8), (u - 9, 0.9), (u - 8.2, 4.7), (u - 12.3, 4.7), (u - 15.2, 3.8), (u - 19.8, 3.8), (18, 3.8), (11, 3.8), (4, 4.6)):
        a.lamp(x, y, top, 18, 8)
    a.box((12.8, WIDE - 0.4, 0.02), (16.6, WIDE / 2, F + 0.01), 'M_Rubber_Play')
    for k in range(4):  # exercise bikes
        x = 12.6 + 2.0 * k
        a.box((0.9, 0.12, 0.12), (x, 1.4, F + 0.3), 'M_Paint_Black').cyl(0.24, 0.08, (x + 0.35, 1.4, F + 0.35), STEEL, axis='y', seg=14)
        a.tube([(x - 0.3, 1.4, F + 0.3), (x - 0.36, 1.4, F + 0.95)], 0.03, STEEL, seg=6).box((0.26, 0.2, 0.07), (x - 0.36, 1.4, F + 0.98), 'M_Paint_Black')
        a.tube([(x + 0.3, 1.4, F + 0.3), (x + 0.4, 1.4, F + 1.15), (x + 0.2, 1.2, F + 1.2)], 0.025, STEEL, seg=6)
        a.collide((1.1, 0.5, 1.1), (x, 1.4, F + 0.55))
    # stairs along the street side, climbing to the south
    hole = (1.7, 8.9, 0.3, 1.9)
    a.flight(8.9, 1.7, 0.3, 1.9, F, F1, 24, 'x', 'M_Luserna_Stone')
    a.floor(0.1, u - 0.1, 0.1, WIDE - 0.1, F1, 'M_Floor_Beech', [hole])
    a.rail((1.75, 1.95), (8.95, 1.95), F1)
    a.rail((8.95, 0.3), (8.95, 1.95), F1)
    # upper floor: mats, big balls, wall bars, changing corner at the north end
    a.wall((u - 7.0, 0), (u - 7.0, WIDE), F1, 8.4, PLASTER, [(3.0, 4.4, F1, F1 + 2.15, 'open')], t=0.15)
    for i in range(6):
        for k in range(2):
            a.box((1.8, 0.65, 0.02), (12.5 + 3.9 * i, 2.8 + 2.4 * k, F1 + 0.02), (BLUE, 'M_Paint_Teal', RED)[(i + k) % 3])
    for k in range(5):
        x = 24 + 2.2 * k
        a.lathe([(0.32 * math.sin(math.pi * i / 8), 0.32 - 0.32 * math.cos(math.pi * i / 8)) for i in range(9)], (x, 7.0, F1), (BLUE, RED, 'M_GTT_Yellow')[k % 3], seg=12)
    a.lockers(u - 6.6, u - 0.4, WIDE - 0.65, WIDE - 0.15, F1, 'y-')
    a.bench(u - 5.5, u - 1.5, 3.4, 3.8, F1)
    for x in (4, 12, 20, 28, 35.5, u - 3.5):
        a.lamp(x, 4.4, 8.4, 30, 11)


def build():
    a = Place(NAME, 'Landmarks', 60000)
    hall(a)
    corner(a)
    b = Place(STREET, 'Landmarks', 60000)
    street(b)
    return a, b


def ways():
    r, tall = 0.3, 1.8
    n = F - 1.13
    return ({
        'yard, porch, foyer, street building': (r, tall, 0.0, [(0, -9), (0, -2), (0, 2), (-1.6, 3.4), (-4.2, 3.6)]),
        'swimmers to the pool, all round it': (r, tall, F, [(-1.3, 13.2), (0.6, 14.3), (4.2, 14.3), (4.2, 10.0), (4.2, 4.0), (33.0, 4.0), (33.0, 20.2), (4.2, 20.4), (4.2, 10.0)]),
        'out of the water': (r, tall, n, [(18, 10), (10, 6.6), (6.4, 6.6), (4.2, 6.6)]),
        'back yard': (r, tall, F, [(16.5, 20.2), (16.5, 26.5), (9.5, 27.5)]),
    }, {
        'lobby, men, showers': (r, tall, F, [(LONG - 2.6, 8.4), (LONG - 2.6, 4.2), (LONG - 4.9, 4.2), (LONG - 5.2, 3.4), (LONG - 11.8, 3.5), (LONG - 12.6, 5.6), (LONG - 12.6, 8.4)]),
        'lobby, women, showers': (r, tall, F, [(LONG - 2.6, 4.2), (LONG - 2.6, 0.95), (LONG - 14.6, 0.95), (LONG - 15.0, 2.0), (LONG - 21.5, 2.2), (LONG - 21.5, 5.4), (LONG - 15.6, 5.4), (LONG - 15.6, 8.4)]),
        'yard, fitness, stairs, upper room': (r, tall, 0.0, [(6.1, 9.4), (6.1, 5), (21.5, 4.6), (10.2, 4.0), (10.2, 1.1), (1.0, 1.1), (0.9, 3.4), (LONG - 8, 4.0), (LONG - 5.6, 3.9), (LONG - 5.9, 2.4), (LONG - 1, 2.4)]),
    })


VIEWS = ({
    'Yard': ((0, 0, 3), (3, -22, 1.8), 22),
    'Pool': ((26, 14, 0.6), (4.0, 2.0, 2.0), 16),
    'Pool_Back': ((6, 8, 1.6), (33.8, 20.8, 2.1), 16),
    'Foyer': ((0, 8, 1.4), (-0.6, 0.9, 1.9), 17),
}, {
    'Street': ((26, 0, 4), (4, -20, 1.8), 20),
    'Men': ((LONG - 12, 4, 1.3), (LONG - 4.6, 5.8, 1.9), 17),
    'Fitness': ((8, 2, 1.8), (22.0, 6.6, 1.9), 17),
    'Upstairs': ((10, 3, 5), (36.8, 6.4, 5.7), 17),
})


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    pair = build()
    w, v = ways(), VIEWS
    # both stand at the same place in the file: each is checked and drawn alone
    hall_ring = [(X0 - 0.4, -0.4), (X1 + 0.4, -0.4), (X1 + 0.4, Y1 + 0.4), (X0 - 0.4, Y1 + 0.4)]
    run(args, pair[0], w[0], [(-20, 60, -40, 0.2), (3, 60, 24.4, 60)], v[0], 'Torino_Nuoto',
        lambda: place(NAME, FRAME, world, 'Torino_Nuoto', ['torinoNuoto'], [(POOL[0], POOL[2]), (POOL[1], POOL[2]), (POOL[1], POOL[3]), (POOL[0], POOL[3])],
                      hall_ring, pair[0].lamps, [((0, -8), 5.0)]))
    nt.reset()
    pair = build()
    run(args, pair[1], w[1], [(-20, LONG + 20, -40, 0), (-20, 26, WIDE, 40), (26, LONG + 4, WIDE, 12)], v[1], 'Torino_Nuoto_Street',
        lambda: place(STREET, S_FRAME, street_world, None, [], [],
                      [(-0.4, -0.4), (LONG + 0.4, -0.4), (LONG + 0.4, WIDE + 0.4), (-0.4, WIDE + 0.4)], pair[1].lamps))


if __name__ == '__main__':
    main()
