"""Public places of Santa Rita (A7): the Casa del Teatro Ragazzi e Giovani, the former military hospital Riberi and Per Kirkeby's walls of brick.

    blender --background --python art/tools/build_public_places.py -- [Teatro] [Riberi] [Galleries] [Kirkeby] [draft] [none]
    npm run unreal; python tools/street_scene.py --layout          (afterwards)

No names: all; Galleries: only that part of the Riberi. `draft`: small pictures, no files; `none`: no pictures. Data: art/refs/Santa_Rita_Places/public_places.json, made by
`study_places.py <tiles> <photos> public`. Sources looked at, never copied: art/refs/README.md.

Theatre. Real: outline (OpenStreetMap); a substation of the 1930s with a high nave and two low aisles, large hall of 676 m2 with 300
seats in steps and a stage of 160 m2, small hall of 133 m2 (the architect's sheet and the press); yellow seats in the middle and grey
at the sides, red curtain, orange wood panels, iron catwalks, bell lamps, a round stair of wood, green steel and red handrail
(photographs of the project); the open-air arena along the avenue with its curved fence (aerial photo of 2010). Invented: heights,
fronts and their colour (no photograph of the outside found), place of every room but the halls, furniture, tiers of the arena, which
is really dug below the ground and here stands on it.

Riberi. Real: outlines of the pavilions, of the galleries, of the chapel and of the command, walls and gates (OpenStreetMap), trees
(aerial photo of 2010), pavilions in ochre plaster on a high basement, glazed galleries on pillars with red lozenges and a terrace with
railing above, the white front of two storeys on corso IV Novembre. Invented: heights, rooms, their use and furniture, the works
hanging in three pavilions (plain colours: the fair The Others was held here in 2019), roofs' pitch, the four lawns of
the garden, the inside of the chapel and the
shape of its windows. The command is closed: one walks
under it through the main gate. The other buildings of the compound are those generated from the map.

Opera per Torino. Real: place and size (OpenStreetMap, Ministry of Culture), two orders of openings, brick, dark coping, grey paving
(photographs). A simplified building of the same size and material, not a copy of the work: number and size of the openings are a guess.
("Punti di vista" by Tony Cragg is already in SM_Armi_Play.)
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402

import nt_art as nt  # noqa: E402
import places_kit as kit  # noqa: E402
from build_circolo_stampa import bar, face, fence, flat, span  # noqa: E402
from nt_art import Asset  # noqa: E402
from rooms import House, level, room, strip  # noqa: E402
from sme_parts import flight, hole, pane, rail, upright, wall  # noqa: E402

DATA = json.loads((nt.ART / 'refs' / 'Santa_Rita_Places' / 'public_places.json').read_text(encoding='utf-8'))
WHITE, CREAM, OCHRE, STONE, LIGHT = 'M_Paint_White', 'M_Plaster_Cream', 'M_Plaster_Ochre', 'M_Luserna_Stone', 'M_Light_White'
GREY, BLACK, RED, TEAL, WOOD, PLY = 'M_Metal_Grey', 'M_Metal_Black', 'M_Paint_Red', 'M_Paint_Teal', 'M_Wood_Bench', 'M_Plywood_Orange'
BRICK, PALE, CONCRETE, DARK, FLAT = 'M_Brick_Turin', 'M_Stone_Light', 'M_Concrete_Stadium', 'M_Panel_Dark', 'M_Roof_Flat'


def ring_of(place, way):
    return next(b[1][:-1] for b in DATA[place]['buildings'] if b[0] == way)


def block(a, x, y, z, mat, hard=True):
    span(a, x, y, z, mat, hard)


# ---- the theatre ----
F, NAVE, AISLE = 0.3, 12.7, 6.3
X0, X1, Y_HALL, Y_END = 5.2, 24.2, -21.0, -56.8


def theatre():
    f = kit.Frame(DATA['Teatro_Ragazzi']['outline'][0])
    a, fit = Asset('SM_Teatro_Ragazzi', 'Landmarks', 90000), Asset('SM_Teatro_Ragazzi_Fit', 'Landmarks', 120000, False)
    rooms = level(F, AISLE, room('theatre', 0, 12.3, 0, 10.8), room('hall', 0, X0, 10.8, 21), room('hall', X0, 12.3, 10.8, 21, h=NAVE),
                  room('hall', 12.3, X1, 8.5, 21, h=NAVE), room('hall', X1, 29.4, 8.5, 21), room('theatre', X0, X1, 21, -Y_END, h=NAVE),
                  strip('v', 0, X0, 21, -Y_END, 'hall=17 wc=5 office'), strip('v', X1, 29.4, 21, -Y_END, 'hall=17 store=4 lab'))
    h = House(a, fit, [rooms], [(18.25, 8.5), (29.4, 30.0)], CREAM, CONCRETE, TEAL, seed=11, dado=TEAL)
    for r in ((0, 12.3, 0, 10.8), (0, X0, 10.8, -Y_END), (X1, 29.4, 8.5, -Y_END)):
        h.roof('flat', *r, F + AISLE)
    h.roof('flat', X0, 12.3, 10.8, 21, F + NAVE)
    h.roof('flat', 12.3, X1, 8.5, 21, F + NAVE)
    h.roof('flat', X0, X1, 21, -Y_END, F + NAVE)
    big_hall(a, fit, h)
    small_hall(a, fit, h)
    foyer(a, fit, h)
    arena(a, f)
    # the machines of the air, as on the aerial photo
    for k in range(5):
        y = -24 - 6.5 * k
        block(a, (9.5, 13.5), (y - 2.2, y + 2.2), (F + NAVE + 0.1, F + NAVE + 1.7), GREY)
        a.tube([(13.5, y, 14.0), (17.5, y, 14.0), (17.5, y + 5, 14.0)], 0.45, 'M_Paint_Silver', seg=10)
    return a, fit, h, f


def seat(f, x, y, z, mat):
    """Looks to -y (the stage)."""
    span(f, (x - 0.23, x + 0.23), (y - 0.24, y + 0.20), (z + 0.36, z + 0.46), mat)
    span(f, (x - 0.23, x + 0.23), (y + 0.20, y + 0.29), (z + 0.40, z + 0.92), mat)
    span(f, (x - 0.03, x + 0.03), (y - 0.05, y + 0.15), (z, z + 0.36), BLACK)


def big_hall(a, fit, h):
    m = (X0 + X1) / 2
    rows, deep, rise = 12, 1.15, 0.34
    back = -23.4
    # 12 rows of 25 = 300 seats; two stairs between the yellow and the grey ones
    half = 25 * 0.52 / 2 + 1.1
    for i in range(rows):  # from the front row
        y1 = back - deep * (rows - 1 - i)
        z = F + rise * (i + 1)
        block(a, (m - half, m + half), (y1 - deep, y1), (F, z), WOOD)
        c = y1 - 0.36
        x = m - 25 * 0.26 - 1.1
        for k in range(25):
            if k in (7, 18):  # 7 grey, 11 yellow, 7 grey
                x += 1.1
            seat(fit, x + 0.26, c, z, 'M_GTT_Yellow' if 7 <= k < 18 else 'M_Seat_Grey')
            x += 0.52
        for s in (-1, 1):  # half steps of the stairs
            q = m + s * (11 * 0.26 + 0.55)
            block(a, (q - 0.5, q + 0.5), (y1 - deep - 0.36, y1 - deep), (z - rise, z - rise / 2), WOOD)
            span(fit, (q - 0.45, q - 0.40), (y1 - deep - 0.01, y1 - deep), (z - 0.1, z - 0.05), 'M_Light_Blue')
    top = F + rise * rows
    span(a, (m - half, m + half), (back, back + 0.08), (F, top + 1.0), DARK, True)
    for s in (-1, 1):
        rail(a, [(m + s * half, back - deep * rows, F + rise), (m + s * half, back, top)], GREY, 0.95, 0.4)
    # stage: 16 x 10 m
    s0, s1, front = m - 8.0, m + 8.0, Y_END + 10.4
    block(a, (s0, s1), (Y_END + 0.4, front), (F, F + 1.0), DARK)
    for s in (-1, 1):
        x = m + s * 7.0
        flight(a, (x - 0.6, x + 0.6), (front + 6 * 0.3, front), F, F + 1.0, 6, 0.3, 'y', DARK, DARK)
    for s in (-1, 1):  # frame of the stage
        block(a, *((sorted((m + s * 5.6, m + s * 8.0))), (front - 0.6, front - 0.25), (F, F + 11.5)), CONCRETE)
        block(a, *((sorted((m + s * 8.0, m + s * 9.35))), (front - 0.6, front - 0.25), (F + 2.4, F + 11.5)), CONCRETE)  # way to the dressing rooms
    block(a, (m - 5.6, m + 5.6), (front - 0.6, front - 0.25), (F + 7.2, F + 11.5), CONCRETE)
    for x0, x1, z0 in ((m - 5.7, m - 4.6, F + 1.0), (m + 4.6, m + 5.7, F + 1.0), (m - 5.7, m + 5.7, F + 6.0)):  # red curtain in folds
        n = max(4, round((x1 - x0) / 0.16))
        rows_ = [[(x0 + (x1 - x0) * k / n, front - 0.78 + 0.07 * (-1) ** k, z) for k in range(n + 1)] for z in (z0, F + 7.4)]
        fit.grid(rows_, 'M_Cloth_Red', smooth=False)
        fit.grid([[(p[0], p[1] - 0.01, p[2]) for p in r] for r in rows_], 'M_Cloth_Red', smooth=False, flip=True)
    span(fit, (s0, s1), (Y_END + 0.6, Y_END + 0.65), (F + 1.0, F + 9), 'M_Cloth_Black')
    for k in range(4):  # wings
        for s in (-1, 1):
            x = m + s * 6.6
            span(fit, (x - 0.9, x + 0.9), (Y_END + 2 + 2 * k, Y_END + 2.04 + 2 * k), (F + 1.0, F + 8.5), 'M_Cloth_Black')
    # pillars, orange panels and lamps of the walls; over a door the pillar starts above it
    hall = next(r for r in h.rooms if r['kind'] == 'theatre' and r['box'][1] > X1 - 0.1)
    for s, x in ((1, X0 + 0.07), (-1, X1 - 0.07)):
        for k in range(7):
            y = -22.6 - 3.95 * k
            if y < front:
                break
            door = any(d[0] == ('x0' if s > 0 else 'x1') and abs(d[1] - y) < d[2] / 2 + 0.5 for d in hall['doors'])
            block(a, sorted((x, x + s * 0.4)), (y - 0.3, y + 0.3), (F + (2.4 if door else 0), F + NAVE - 0.3), CONCRETE)
            y1 = y - 0.35
            for z0, z1 in ((3.6, 4.6), (4.65, 5.65), (5.7, 6.7), (8.0, 9.0), (9.05, 10.05)):
                span(fit, sorted((x + s * 0.02, x + s * 0.12)), (max(front, y1 - 3.2), y1), (z0, z1), PLY)
            fit.tube([(x + s * 0.4, y, 6.0), (x + s * 0.62, y, 6.0), (x + s * 0.62, y, 7.4)], 0.03, BLACK, seg=6)
            for d in (-0.18, 0.18):
                fit.lathe([(0.0, -0.13), (0.10, -0.09), (0.13, 0), (0.10, 0.09), (0.0, 0.13)], (x + s * 0.62, y + d, 6.9), LIGHT, seg=10)
            if k in (1, 3, 5):
                h.lamps.append((x + s * 1.0, y, 6.8, 380, 13, 1))
    h.lamps.append((m, Y_END + 6, F + 6.5, 700, 14, 0))
    # catwalks under the ceiling
    z = F + 9.6
    for y in (-25.5, -31, -36.5, -42):
        for d in (-0.5, 0.5):
            span(fit, (X0 + 0.5, X1 - 0.5), (y + d - 0.05, y + d + 0.05), (z, z + 0.16), BLACK)
            span(fit, (X0 + 0.5, X1 - 0.5), (y + d - 0.03, y + d + 0.03), (z + 1.0, z + 1.06), BLACK)
            for k in range(10):
                x = X0 + 1 + 1.88 * k
                span(fit, (x - 0.03, x + 0.03), (y + d - 0.03, y + d + 0.03), (z, z + 3.0 if k % 3 == 0 else z + 1.06), BLACK)
        for k in range(8):
            x = X0 + 1.6 + 2.2 * k
            fit.cyl(0.13, 0.34, (x, y, z - 0.25), BLACK, seg=8, r2=0.09)
        span(fit, (X0 + 0.5, X1 - 0.5), (y - 0.5, y + 0.5), (z - 0.02, z), 'M_Metal_Black')


def small_hall(a, fit, h):
    """Black box of 12.3 x 10.8 m: loose stage at the west end, low steps with seats."""
    block(a, (0.6, 4.2), (-9.6, -1.2), (F, F + 0.45), DARK)
    for i in range(4):
        x = 6.0 + 0.95 * i
        block(a, (x, 9.8), (-8.4, -1.4), (F + 0.24 * i, F + 0.24 * (i + 1)), WOOD)
        for k in range(12):
            y = -8.1 + 0.55 * k
            z = F + 0.24 * (i + 1)
            span(fit, (x + 0.30, x + 0.72), (y, y + 0.46), (z + 0.36, z + 0.45), RED)
            span(fit, (x + 0.72, x + 0.80), (y, y + 0.46), (z + 0.0, z + 0.9), RED)
    span(fit, (0.45, 0.5), (-10.2, -0.6), (F, F + 5), 'M_Cloth_Black')
    for y in (-8, -5.4, -2.8):
        fit.tube([(4.6, y, F + 5.2), (4.6, y, F + 4.7)], 0.02, BLACK, seg=5)
        fit.cyl(0.13, 0.3, (4.6, y, F + 4.6), BLACK, seg=8)
    h.lamps.append((4.5, -5.4, F + 4.4, 380, 10, 1))


def foyer(a, fit, h):
    g, r0, r1, c = 4.7, 0.75, 2.2, (20.5, -15.0)  # gallery floor, stair
    edge = c[1] - r1 - 0.05
    block(a, (X0 + 0.1, X1 - 0.1), (Y_HALL + 0.1, edge), (g - 0.25, g), WOOD)
    span(fit, (X0 + 0.1, X1 - 0.1), (edge - 0.02, edge + 0.02), (g - 0.32, g + 0.02), TEAL)
    way = (c[0] - 0.1, c[0] + 1.3)
    for x0, x1 in ((X0 + 0.1, way[0]), (way[1], X1 - 0.1)):
        rail(a, [(x0, edge - 0.04, g), (x1, edge - 0.04, g)], TEAL, 1.05, 0.5)
        span(fit, (x0, x1), (edge - 0.06, edge - 0.02), (g + 1.03, g + 1.09), RED)
    for x in (X0 + 2.5, 14.5):
        a.cyl(0.14, g - 0.25 - F, (x, edge - 0.4, (g - 0.25 + F) / 2), TEAL, seg=12)
        a.collide((0.28, 0.28, g - F), (x, edge - 0.4, (g + F) / 2))
    n, sweep, start = 26, math.radians(300), math.radians(-30)
    rise = (g - F) / n
    inner, outer = [], []
    for i in range(n):
        t0, t1 = start + sweep * i / n, start + sweep * (i + 1) / n
        z = F + rise * (i + 1)
        q = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for r, t in ((r0, t0), (r1, t0), (r1, t1), (r0, t1))]
        flat(a, q, z, WOOD)
        flat(a, q, z - 0.12, PLY, down=True)
        for u, v in zip(q, q[1:] + q[:1]):
            face(a, [(*u, z - 0.12), (*v, z - 0.12), (*v, z), (*u, z)], (v[1] - u[1], u[0] - v[0], 0), WOOD)
        a.collide_hull([(*p, zz) for p in q for zz in (max(F - 0.05, z - 0.3), z)])
        m = (t0 + t1) / 2
        inner.append((c[0] + r0 * math.cos(m), c[1] + r0 * math.sin(m), z))
        outer.append((c[0] + r1 * math.cos(m), c[1] + r1 * math.sin(m), z))
    for line, k in ((inner, n), (outer, n - 1)):
        line = line[:k]
        a.tube([(x, y, z - 0.12) for x, y, z in line], 0.09, TEAL, seg=6)
        a.tube([(x, y, z + 0.95) for x, y, z in line], 0.03, RED if line[0] == outer[0] else TEAL, seg=6)
        for x, y, z in line[::3]:
            a.box((0.05, 0.05, 1.0), (x, y, z + 0.45), TEAL)
        for p, q in zip(line, line[1:]):
            d = math.dist(p[:2], q[:2])
            nx, ny = -(q[1] - p[1]) / d * 0.04, (q[0] - p[0]) / d * 0.04
            a.collide_hull([(v[0] + s * nx, v[1] + s * ny, v[2] + z) for v in (p, q) for s in (-1, 1) for z in (0, 0.95)])
    a.cyl(0.07, g + 0.95 - F, (*c, (g + 0.95 + F) / 2), TEAL, seg=10)
    a.collide((0.14, 0.14, g - F), (*c, (g + F) / 2))
    block(a, way, (edge - 0.02, c[1] - 1.35), (g - 0.12, g), WOOD)
    rail(a, [(way[1], edge, g), (way[1], c[1] - 1.3, g)], TEAL, 1.05, 0.5)
    # beams, bell lamps
    for y in (-10.5, -14.7, -18.9):
        span(fit, (X0 + 0.4, X1 - 0.4), (y - 0.25, y + 0.25), (F + NAVE - 0.8, F + NAVE - 0.31), TEAL)
    for x in (13.8, 18.2, 22.4):
        for y in (-12.6, -16.8):
            fit.tube([(x, y, F + NAVE - 0.4), (x, y, 9.6)], 0.012, BLACK, seg=4)
            fit.lathe([(0.10, 0.45), (0.16, 0.35), (0.30, 0.1), (0.34, 0.0), (0.30, 0.0)], (x, y, 9.2), 'M_Paint_Silver', seg=14)
            fit.lathe([(0.0, -0.02), (0.29, 0.02)], (x, y, 9.2), LIGHT, seg=14)
    h.lamps.append((16, -14, 8.8, 900, 18, 0))
    # tickets, books, bar
    for x, y, w, d, top in ((14.0, -11.3, 2.6, 0.8, WOOD), (2.6, -13.0, 3.6, 0.8, WOOD)):
        block(a, (x - w / 2, x + w / 2), (y - d / 2, y + d / 2), (F, F + 1.0), TEAL)
        span(fit, (x - w / 2 - 0.05, x + w / 2 + 0.05), (y - d / 2 - 0.05, y + d / 2 + 0.05), (F + 1.0, F + 1.05), top)
    rnd = random.Random(4)
    for k in range(3):  # shelves of books for children
        y = -10.6 - 1.9 * k
        x = 28.6
        block(a, (x, x + 0.35), (y - 0.8, y + 0.8), (F, F + 1.3), WOOD)
        for s in range(3):
            for b in range(9):
                span(fit, (x - 0.03, x), (y - 0.75 + 0.165 * b, y - 0.61 + 0.165 * b), (F + 0.12 + 0.4 * s, F + 0.42 + 0.4 * s), rnd.choice((RED, TEAL, 'M_GTT_Yellow', 'M_Paint_Blue', WHITE)))
    for k in range(3):  # tables of the bar
        x, y = 1.6 + 1.3 * (k % 2), -15.6 - 1.7 * k
        fit.cyl(0.32, 0.03, (x, y, F + 0.73), WOOD, seg=14)
        fit.cyl(0.03, 0.72, (x, y, F + 0.36), BLACK, seg=8)
        a.collide((0.4, 0.4, 0.75), (x, y, F + 0.37))
        for s in (-1, 1):
            span(fit, (x + s * 0.62 - 0.19, x + s * 0.62 + 0.19), (y - 0.19, y + 0.19), (F + 0.43, F + 0.47), RED)
            span(fit, (x + s * 0.8 - 0.02, x + s * 0.8 + 0.02), (y - 0.19, y + 0.19), (F, F + 0.85), GREY)


FENCE = [(29.6, -57.2), (34.0, -57.0), (40.0, -52.5), (44.0, -45.0), (46.5, -36.0), (47.2, -26.0), (45.5, -16.0), (41.0, -9.0), (33.0, -8.0)]


def arena(a, f):
    flat(a, [(29.5, -56.6), (34.0, -56.6), (39.8, -52.2), (43.7, -44.8), (46.2, -36), (46.9, -26), (45.2, -16.2), (40.8, -9.4), (33, -8.4), (29.5, -8.4)], 0.04, 'M_Paving_Blocks')
    block(a, (31.5, 41.5), (-37.5, -29.5), (0, 0.45), WOOD)  # stage
    block(a, (32.5, 40.5), (-38.0, -37.5), (0, 0.22), WOOD)
    for i in range(6):  # tiers, facing the stage
        y = -25.0 + 0.9 * i
        block(a, (30.8, 43.0 - 0.15 * i), (y, y + 0.9 if i < 5 else y + 1.4), (0, 0.36 * (i + 1)), CONCRETE)
        span(a, (31.0, 42.8 - 0.15 * i), (y + 0.05, y + 0.45), (0.36 * (i + 1), 0.36 * (i + 1) + 0.04), WOOD)
        block(a, (36.2, 37.4), (y - 0.3, y), (0.36 * i, 0.36 * i + 0.18), STONE)
    rail(a, [(30.8, -19.1, 2.16), (42.2, -19.1, 2.16)], GREY, 1.0, 0.4)
    fence(a, FENCE, [(33.0, -8.0), (43.0, -12.0)], h=2.2, screen=0, closed=False, gap=1.6)
    for x, y in ((31.0, -40.0), (42.6, -40.0)):
        a.tube([(x, y, 0), (x, y, 5.5)], 0.06, BLACK, seg=8)
        for k in range(3):
            a.box((0.28, 0.2, 0.24), (x, y + 0.2, 4.2 + 0.5 * k), BLACK)


# ---- the hospital ----
Z = 2.4  # main floor of pavilions and galleries, on the basement
ROW1 = dict(A='425273033', B='425273036', C='425273038')  # those of the fair
ROW2 = dict(D='425273034', E='425273035', F='425273031')
GALLERIES = ['425273132', '425273117', '425273121', '425273115', '425273122', '425273130', '425273114', '425273116', '425273129', '425273127']


class Pavilion(House):
    """The door towards the gallery has no steps outside: the gallery's floor is there."""
    gallery = ()

    def porch(self, at, n, z, wide):
        if any(math.dist(at, g) < 1.0 for g in self.gallery):
            return
        super().porch(at, n, z, wide)


def pavilion(name):
    row1 = name in ROW1
    f = kit.Frame(ring_of('Riberi', (ROW1 if row1 else ROW2)[name]))
    a, fit = Asset('SM_Riberi_Pavilion_' + name, 'Landmarks', 60000), Asset('SM_Riberi_Pavilion_{}_Fit'.format(name), 'Landmarks', 60000, False)
    kind = 'expo' if row1 else 'office'
    # u across, v along: head, body with a corridor in the middle, head
    if row1:
        w0, w1, v1, v2, end, h0, h1, k0, k1 = 2.1, 13.1, 8.7, 53.9, 62.8, 1.4, 14.2, 0.0, 15.3
    else:
        w0, w1, v1, v2, end, h0, h1, k0, k1 = 1.9, 13.5, 9.6, 54.4, 62.8, 0.0, 16.0, 1.0, 14.4
    m = (w0 + w1) / 2
    parts = [strip('u', h0, h1, 0, v1 - 3.0, '{0} hall=3.2 {0}'.format(kind)), room('hall', h0, h1, v1 - 3.0, v1),
             strip('v', w0, m - 1.2, v1, v2, ' '.join([kind] * 6)), room('hall', m - 1.2, m + 1.2, v1, v2), strip('v', m + 1.2, w1, v1, v2, ' '.join([kind] * 6)),
             room('hall', k0, k1, v2, v2 + 3.0), strip('u', k0, k1, v2 + 3.0, end, 'wc hall=3.2 store')]
    c0 = next(r['r'] for r in parts[0] if r['kind'] == 'hall')
    c1 = next(r['r'] for r in parts[6] if r['kind'] == 'hall')
    near, far = ((c0[0] + c0[1]) / 2, 0.0), ((c1[0] + c1[1]) / 2, end)
    Pavilion.gallery = [(near[0], 0.0)] if row1 else [(far[0], -end)]
    h = Pavilion(a, fit, [level(Z, 5.0, parts)], [near, far], OCHRE, CREAM, 'M_Metal_DarkGreen', seed=ord(name), dado='M_Plaster_Grey')
    top = Z + 5.0
    h.roof('hip', w0, w1, v1 - 0.4, v2 + 0.4, top, 2.3, axis='v')
    h.roof('hip', h0, h1, 0, v1, top - 0.05, 1.9)
    h.roof('hip', k0, k1, v2, end, top - 0.05, 1.9)
    for v in range(8):  # windows of the basement
        y = -(v1 + 3 + 5.6 * v)
        for x, out in ((w0, -1), (w1, 1)):
            pane(a, y, 1.0, 0.75, 1.85, x, out, 0.25, axis='y')
    if row1:
        works(a, fit, h, name)
    return a, fit, h, f, [near, far][1 if row1 else 0]


def works(a, fit, h, name):
    """Plain canvases on the inner walls and a few plinths with simple solids."""
    rnd = random.Random(name)
    colours = (RED, TEAL, 'M_Paint_Blue', 'M_GTT_Yellow', WHITE, BLACK, 'M_Paint_Maroon', 'M_Hard_Court_Orange', 'M_Cloth_Beige')
    for r in h.rooms:
        if r['kind'] != 'expo':
            continue
        x0, x1, y0, y1 = r['box']
        for y, s in ((y0 + 0.11, 1), (y1 - 0.11, -1)):
            if any(d[0] == ('y0' if s > 0 else 'y1') for d in r['doors']) or ('y0' if s > 0 else 'y1') in r['glass']:
                continue
            w, t = rnd.uniform(1.2, 2.4), rnd.uniform(1.0, 1.7)
            c = (x0 + x1) / 2
            span(fit, (c - w / 2 - 0.04, c + w / 2 + 0.04), sorted((y, y + s * 0.05)), (Z + 1.6 - t / 2 - 0.04, Z + 1.6 + t / 2 + 0.04), BLACK)
            cut = rnd.uniform(0.25, 0.75)
            for u0, u1 in ((0, cut), (cut, 1)):
                span(fit, (c - w / 2 + w * u0, c - w / 2 + w * u1), sorted((y, y + s * 0.07)), (Z + 1.6 - t / 2, Z + 1.6 + t / 2), rnd.choice(colours))
        if rnd.random() < 0.6 and y1 - y0 > 5:
            x, y = (x0 + x1) / 2 + rnd.uniform(-0.3, 0.3), (y0 + y1) / 2 + 1.9 * rnd.choice((-1, 1))
            span(fit, (x - 0.3, x + 0.3), (y - 0.3, y + 0.3), (Z, Z + 0.95), WHITE)
            a.collide((0.6, 0.6, 1.4), (x, y, Z + 0.7))
            if rnd.random() < 0.5:
                fit.cyl(0.18, 0.5, (x, y, Z + 1.2), rnd.choice(colours), seg=16, r2=rnd.choice((0.02, 0.18)))
            else:
                fit.box((0.3, 0.3, 0.3), (x, y, Z + 1.16), rnd.choice(colours), rot=(20, 30, 10))


def corners(ring, tol=0.03):
    """The corners of a convex outline, without the points that lie along its sides."""
    out = list(ring)
    i = 0
    while i < len(out) and len(out) > 3:
        if kit.seg_dist(out[i], out[i - 1], out[(i + 1) % len(out)]) < tol:
            del out[i]
            i = 0
        else:
            i += 1
    return out


def pieces(ring, others):
    """The sides of an outline cut where another outline touches them: (p, q, shared)."""
    out = []
    for p, q in zip(ring, ring[1:] + ring[:1]):
        d = math.dist(p, q)
        if d < 0.05:
            continue
        cuts = {0.0, d}
        for o in others:
            for v in o:
                if kit.seg_dist(v, p, q) < 0.25:
                    cuts.add(max(0.0, min(d, ((v[0] - p[0]) * (q[0] - p[0]) + (v[1] - p[1]) * (q[1] - p[1])) / d)))
        cuts = sorted(cuts)
        at = lambda s: (p[0] + (q[0] - p[0]) * s / d, p[1] + (q[1] - p[1]) * s / d)  # noqa: E731
        for s0, s1 in zip(cuts, cuts[1:]):
            if s1 - s0 > 0.12:
                mid = at((s0 + s1) / 2)
                out.append((at(s0), at(s1), any(kit.edge_dist(mid, o) < 0.3 for o in others)))
    return out


def galleries():
    f = kit.Frame(ring_of('Riberi', ROW1['A']))
    a = Asset('SM_Riberi_Galleries', 'Landmarks', 90000)
    rings = {g: [f.xy(p) for p in ring_of('Riberi', g)] for g in GALLERIES}
    heads = [[f.xy(p) for p in ring_of('Riberi', w)] for w in (*ROW1.values(), *ROW2.values())]
    stairs = {'425273117', '425273115', '425273116', '425273129'}
    lamps, steps, top = [], [], Z + 3.5
    for g, ring in rings.items():
        if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1])) < 0:
            ring = ring[::-1]
        others = [r for k, r in rings.items() if k != g] + heads
        flat(a, ring, Z, 'M_Mosaic_Marble')
        flat(a, ring, Z - 0.3, CREAM, down=True)
        flat(a, ring, top, 'M_Plaster_White', down=True)
        flat(a, ring, top + 0.3, FLAT)
        box = corners(ring)
        upright(a, box, Z - 0.3, Z)
        upright(a, box, top, top + 0.3)
        c = [sum(p[k] for p in ring) / len(ring) for k in (0, 1)]
        lamps.append((*c, top - 0.4, 260, 10))
        sides = pieces(ring, others)
        longest = max((s for s in sides if not s[2]), key=lambda s: math.dist(s[0], s[1]), default=None)
        middle = f.xy((262.0, -140.0))  # the garden between the two rows
        inner = max((s for s in sides if not s[2] and math.dist(s[0], s[1]) > 6), key=lambda s: -math.dist(((s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2), middle), default=longest)
        for s in sides:
            p, q, shared = s
            if shared:
                continue
            bay(a, p, q, top, g in stairs and s is inner, steps)
    return a, f, lamps, steps


def bay(a, p, q, top, door, steps):
    """Glazed side of a gallery: pillars below, parapet, windows with lozenges, cornice and railing of the terrace."""
    d = math.dist(p, q)
    u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    n = (u[1], -u[0])

    def at(s, o=0.0):
        return p[0] + u[0] * s + n[0] * o, p[1] + u[1] * s + n[1] * o

    def board(s0, s1, z0, z1, w, mat, o=-0.12, hard=False):
        bar(a, at(s0, o), at(s1, o), z0, z1, w, mat, hard)
    count = max(1, round(d / 2.3))
    if door and count % 2 == 0:
        count += 1
    w = d / count
    gate = count // 2 if door else -1
    board(0, d, Z - 0.42, Z - 0.01, 0.30, CREAM)
    board(0, d, top - 0.35, top + 0.34, 0.30, CREAM)
    board(0, d, top + 0.34, top + 0.42, 0.52, PALE)
    for i in range(count + 1):
        s = min(max(w * i, 0.12), d - 0.12)
        x, y = at(s, -0.12)
        a.cyl(0.13, Z - 0.4, (x, y, (Z - 0.4) / 2), CREAM, seg=8)
        a.collide((0.26, 0.26, Z), (x, y, Z / 2))
        board(max(0, s - 0.12), min(d, s + 0.12), Z, top - 0.3, 0.26, CREAM)
        a.box((0.2, 0.2, 0.95), (x, y, top + 0.85), PALE)
    for i in range(count):
        s0, s1 = w * i + 0.12, w * (i + 1) - 0.12
        for z in (0.55, 0.95):  # railing of the terrace
            board(s0, s1, top + z, top + z + 0.035, 0.03, BLACK)
        for k in range(1, 6):
            v = s0 + (s1 - s0) * k / 6
            board(v - 0.012, v + 0.012, top + 0.42, top + 0.95, 0.024, BLACK)
        m = (s0 + s1) / 2
        if i == gate:
            continue
        board(s0, s1, Z, Z + 0.12, 0.2, PALE)
        board(s0, s1, Z + 0.72, Z + 0.84, 0.24, PALE)
        for k in range(5):  # balusters
            v = s0 + (s1 - s0) * (k + 0.5) / 5
            x, y = at(v, -0.12)
            a.lathe([(0.05, 0), (0.08, 0.2), (0.04, 0.42), (0.06, 0.6)], (x, y, Z + 0.12), CREAM, seg=7)
        board(s0, s1, Z + 0.2, Z + 0.7, 0.02, 'M_Polycarbonate', -0.2)
        for k in range(5):
            v = s0 + (s1 - s0) * k / 4
            board(v - 0.025, v + 0.025, Z + 0.84, top - 0.35, 0.05, WHITE)
        for z in (Z + 1.5, Z + 2.55):
            board(s0, s1, z - 0.025, z + 0.025, 0.05, WHITE)
        z = Z + 2.02
        for o, k in ((-0.08, 1), (-0.16, -1)):  # red lozenge
            face(a, [(*at(m - 0.17, o), z), (*at(m, o), z - 0.23), (*at(m + 0.17, o), z), (*at(m, o), z + 0.23)], (n[0] * k, n[1] * k, 0), 'M_Paint_Maroon')
    if gate >= 0:
        g0, g1 = w * gate, w * (gate + 1)
        board(0, g0, Z, top, 0.24, None, hard=True)
        board(g1, d, Z, top, 0.24, None, hard=True)
        c, k = (g0 + g1) / 2, 15
        half = w / 2 - 0.15
        for i in range(k):  # steps down to the garden
            z = Z - Z / k * i
            o0, o1 = 0.30 * i, 0.30 * (i + 1)
            r = [at(c - half, o0), at(c + half, o0), at(c + half, o1), at(c - half, o1)]
            flat(a, r, z, STONE)
            for v, e in zip(r, r[1:] + r[:1]):
                face(a, [(*v, 0), (*e, 0), (*e, z), (*v, z)], (e[1] - v[1], v[0] - e[0], 0), CREAM)
        a.collide_hull([(*at(c + s, o), z) for s in (-half, half) for o, z in ((0, 0), (0, Z), (0.30 * k, 0.05), (0.30 * k, 0), (-0.3, Z), (-0.3, Z - 0.3))])
        for s in (-half, half):
            rail(a, [(*at(c + s, 0.05), Z), (*at(c + s, 0.30 * k), 0.1)], BLACK, 0.95, 0.3)
        steps.append((at(c, 0.30 * k + 0.8), n))
    else:
        board(0, d, Z, top, 0.24, None, hard=True)


def chapel():
    f = kit.Frame(ring_of('Riberi', '425273135'))
    a, fit = Asset('SM_Riberi_Chapel', 'Landmarks', 40000), Asset('SM_Riberi_Chapel_Fit', 'Landmarks', 20000, False)
    lim = {}
    for w in ('425273125', '425273100', '425273102'):
        q = [f.xy(p) for p in ring_of('Riberi', w)]
        lim[w] = (min(p[0] for p in q), max(p[0] for p in q), min(-p[1] for p in q), max(-p[1] for p in q))
    ap, n, s = lim['425273125'], lim['425273100'], lim['425273102']
    print('  chapel', {k: [round(v, 1) for v in q] for k, q in lim.items()})
    west = min(n[0], s[0])
    rooms = level(0.45, 7.0, room('chapel', ap[0] + 1.5, 8.6, 1.0, 14.5), room('hall', 8.6, 11.2, 1.0, 14.5), room('hall', west, 11.2, n[2], 1.0, h=3.8), room('hall', west, 11.2, 14.5, s[3], h=3.8))
    h = House(a, fit, [rooms], [(11.2, 7.75)], 'M_Plaster_Yellow', PALE, 'M_Metal_DarkGreen', seed=3, dado='M_Marble_Cream')
    for r in ((ap[0] + 1.5, 11.2, 1.0, 14.5, 7.45), (west, 11.2, n[2], 1.0, 4.25), (west, 11.2, 14.5, s[3], 4.25)):
        h.roof('flat', *r)
    for w, d in ((0.12, 1.8),):  # cross on the front
        span(a, (11.3, 11.42), (-7.75 - w / 2, -7.75 + w / 2), (8.0, 8.0 + d), BLACK)
        span(a, (11.3, 11.42), (-8.35, -7.15), (9.1, 9.1 + w), BLACK)
    return a, fit, h, f


def command():
    f = kit.Frame(ring_of('Riberi', '425273138'))
    a = Asset('SM_Riberi_Command', 'Landmarks', 40000)
    wide, y0, y1 = 12.23, -101.07, 5.59  # the body and its two ends
    ring = [(0.0, y0), (wide, y0), (wide, y1), (0.0, y1)]
    white, mid, top = 'M_Plaster_White', 5.4, 10.6
    for p, q in zip(ring, ring[1:] + ring[:1]):
        d = math.dist(p, q)
        n = max(1, round(d / 3.6))
        street, across = p[0] == q[0] == wide, p[0] == q[0]
        n += across and n % 2 == 0
        w = d / n
        gate = n // 2 if across else -1
        low = [hole(w * (i + 0.5), 1.25, 1.5, 4.1, 'dark', 0.55, bars=(0.62,)) if i != gate else hole(w * (i + 0.5), 3.0, 0.0, 4.4, 'gap', 0.9) for i in range(n)]
        high = [hole(w * (i + 0.5), 1.2, mid + 1.0, mid + 3.3, 'dark', bars=(0.68,)) for i in range(n)]
        wall(a, p, q, 0, mid, low, white, t=0.45)
        wall(a, p, q, mid, top, high, white, t=0.45)
        u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
        o = (u[1], -u[0])

        def board(s0, s1, z0, z1, out, mat):
            k = out / 2
            bar(a, (p[0] + u[0] * s0 + o[0] * k, p[1] + u[1] * s0 + o[1] * k), (p[0] + u[0] * s1 + o[0] * k, p[1] + u[1] * s1 + o[1] * k), z0, z1, out, mat)
        s = 0.0
        for g in ([low[gate]] if gate >= 0 else []) + [dict(c=d + 1, w=2)]:
            board(s, min(d, g['c'] - g['w'] / 2 - 0.15), 0, 1.1, 0.10, STONE)
            s = g['c'] + g['w'] / 2 + 0.15
        for i in range(1, 8):  # joints of the ground floor
            z = 1.1 + 0.53 * i
            for g0, g1 in zip([dict(c=-0.8, w=1.6)] + low, low + [dict(c=d + 0.8, w=1.6)]):
                b0, b1 = g0['c'] + g0['w'] / 2 + 0.12, g1['c'] - g1['w'] / 2 - 0.12
                if b1 - b0 > 0.2 and z < 5:
                    board(b0, b1, z - 0.45, z - 0.04, 0.045, white)
        board(0, d, mid - 0.2, mid + 0.12, 0.16, PALE)
        board(0, d, top - 0.45, top - 0.1, 0.28, PALE)
        board(0, d, top - 0.1, top + 0.1, 0.5, PALE)
        for h in high:  # hoods over the windows
            c = h['c']
            board(c - 0.85, c + 0.85, mid + 3.42, mid + 3.56, 0.24, PALE)
            pts = [(c + 0.8 * math.cos(math.pi * k / 8), mid + 3.56 + 0.36 * math.sin(math.pi * k / 8)) for k in range(9)]
            face(a, [(p[0] + u[0] * v + o[0] * 0.2, p[1] + u[1] * v + o[1] * 0.2, z) for v, z in pts], (*o, 0), PALE)
        if street:
            for c in (d * 0.12, d * 0.5, d * 0.88):  # crests
                board(c - 2.6, c + 2.6, top + 0.1, top + 1.1, 0.4, white)
                board(c - 1.4, c + 1.4, top + 1.1, top + 1.6, 0.4, white)
    m = (y0 + y1) / 2  # the passage under the building
    for s in (-1, 1):
        span(a, (0.4, wide - 0.4), sorted((m + s * 1.5, m + s * 1.65)), (0, 4.6), white, True)
    flat(a, [(0.3, m - 1.6), (wide - 0.3, m - 1.6), (wide - 0.3, m + 1.6), (0.3, m + 1.6)], 4.55, white, down=True)
    flat(a, [(0, m - 1.6), (wide, m - 1.6), (wide, m + 1.6), (0, m + 1.6)], 0.03, STONE)
    flat(a, ring, top + 0.08, FLAT)
    span(a, (0.3, wide - 0.3), (y0 + 0.3, y1 - 0.3), (top - 0.2, top + 0.08), None, True)
    return a, f


def grounds():
    """The walls of the compound with their gaps at the gates, the garden and the trees."""
    d = DATA['Riberi']
    f = kit.Frame(ring_of('Riberi', ROW1['A']))
    a = Asset('SM_Riberi_Walls', 'Landmarks', 20000)
    gates = [p for _i, p, t in d['things'] if t.get('barrier') == 'gate']
    for _i, pts, t in d['walls']:
        if t.get('barrier') != 'wall':
            continue
        for p, q in zip(pts, pts[1:]):
            n = max(1, round(math.dist(p, q) / 3.2))
            for k in range(n):
                s, e = ([p[j] + (q[j] - p[j]) * g / n for j in (0, 1)] for g in (k, k + 1))
                if any(kit.seg_dist(g, s, e) < 2.0 for g in gates):
                    continue
                s, e = f.xy(s), f.xy(e)
                bar(a, s, e, 0, 2.7, 0.3, BRICK, True)
                bar(a, s, e, 2.7, 2.82, 0.42, PALE)
                a.box((0.44, 0.44, 2.95), (*s, 1.475), BRICK)
    solids = [[f.xy(p) for p in b[1][:-1]] for b in d['buildings']]

    def busy(p, gap):
        return any(kit.inside(p, r) or kit.edge_dist(p, r) < gap for r in solids)
    trees, _t = kit.trees(d, f, busy, seed=66, ring=kit.shrink(d['outline'][0], 1.0))
    q = [f.xy(p) for p in ((206.4, -132.0), (287.9, -91.3), (315.9, -146.5), (233.7, -187.9))]  # between the two galleries
    x0, x1 = max(q[0][0], q[3][0]) + 6, min(q[1][0], q[2][0]) - 6
    y0, y1 = max(q[0][1], q[1][1]) + 7, min(q[2][1], q[3][1]) - 7
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    for u0, u1 in ((x0, mx - 1.5), (mx + 1.5, x1)):  # four lawns, paths crossing between them
        for v0, v1 in ((y0, my - 1.5), (my + 1.5, y1)):
            flat(a, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], 0.04, 'M_Grass_Park')
    print('  lawns', [round(v, 1) for v in (x0, x1, y0, y1)])
    lights = []
    middle = [(222, -140), (240, -170), (262, -160), (285, -146), (308, -134), (246, -128), (268, -117), (292, -106)]
    for p in middle:
        x, y = f.xy(p)
        a.tube([(x, y, 0), (x, y, 3.4)], 0.045, BLACK, seg=8)
        a.lathe([(0.0, 0.0), (0.16, 0.05), (0.2, 0.2), (0.12, 0.36), (0, 0.4)], (x, y, 3.4), LIGHT, seg=10)
        a.collide((0.12, 0.12, 3.4), (x, y, 1.7))
        lights.append((x, y, 3.6, 300, 12))
    return a, f, trees, lights, gates


# ---- the sculptures ----

def kirkeby():
    """Two walls of brick 25 m long, 6 m apart, with two orders of openings, joined at the ends: one walks through."""
    a = Asset('SM_Opera_per_Torino', 'Landmarks', 9000)
    lx, ly, top, t = 25.0, 6.0, 5.83, 0.55
    x0, x1, y0, y1 = -lx / 2, lx / 2, -ly / 2, ly / 2
    flat(a, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.03, 'M_Paving_Blocks')
    n = 14

    def side(p, q, holes):
        wall(a, p, q, 0, top, holes, BRICK, BRICK, t, solid=False, caps=False)
    pitch = (lx - 1.0) / n
    for p, q in (((x0, y0), (x1, y0)), ((x1, y1), (x0, y1))):
        cs = [0.5 + pitch * (i + 0.5) for i in range(n)]
        side(p, q, [hole(c, pitch - 0.72, 0, 2.45, 'gap') for c in cs] + [hole(c, pitch - 0.72, 3.2, 5.1, 'gap') for c in cs])
    ends = [1.35, 4.65]
    for p, q in (((x1, y0), (x1, y1)), ((x0, y1), (x0, y0))):
        side(p, q, [hole(c, 1.2, 0, 2.45, 'gap') for c in ends] + [hole(c, 1.2, 3.2, 5.1, 'gap') for c in ends])
    for y, s in ((y0, 1), (y1, -1)):
        for i in range(n + 1):  # piers
            c = x0 + 0.5 + pitch * i
            a.collide((0.72 if 0 < i < n else 1.0, t, 2.45), (min(max(c, x0 + 0.5), x1 - 0.5), y + s * t / 2, 1.225))
        a.collide((lx, t, top - 2.45), (0, y + s * t / 2, (top + 2.45) / 2))
        span(a, (x0 - 0.04, x1 + 0.04), sorted((y - s * 0.04, y + s * (t + 0.04))), (top, top + 0.05), BLACK)
        for i in range(n):  # marble sills
            c = x0 + 0.5 + pitch * (i + 0.5)
            span(a, (c - pitch / 2 + 0.34, c + pitch / 2 - 0.34), sorted((y - s * 0.03, y + s * (t + 0.03))), (3.2, 3.24), 'M_Marble_Green')
    for x, s in ((x0, 1), (x1, -1)):
        a.collide((t, 2.1, 2.45), (x + s * t / 2, 0, 1.225))
        a.collide((t, ly, top - 2.45), (x + s * t / 2, 0, (top + 2.45) / 2))
        block(a, sorted((x - s * 0.22, x)), (-0.75, 0.75), (0, top), BRICK)
        span(a, sorted((x - s * 0.02, x + s * t)), (y0, y1), (top, top + 0.05), BLACK)
    return a


# ---- files and pictures ----

def shot(name, target, eye, lens, draft):
    nt.camera(target, eye, lens)
    nt.render(nt.ART / 'renders' / ('A7_' + name + '.jpg'), (560, 374) if draft else (1200, 800), 6 if draft else 18)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    draft, none = 'draft' in args, 'none' in args
    names = [n for n in args if n not in ('draft', 'none')] or ['Teatro', 'Riberi', 'Kirkeby']
    rows, report = {}, []

    def done(assets, blend):
        for a in assets:
            print('  {:28s} {} triangles, {} shapes'.format(a.name, sum(len(p.verts) - 2 for p in a.bm.faces), len(a.ucx)))
            if not draft:
                a.export()
                report.append(a)
            a.place()
        if not draft:
            nt.save(blend)

    def where(f):
        return dict(at=[round(v, 2) for v in f.o], front=[round(v, 4) for v in f.front])

    def lit(f, lamps, most):
        return [[*f.world(q[0], q[1]), round(q[2], 2), q[3], q[4]] for q in sorted(lamps, key=lambda q: q[5] if len(q) > 5 else 0)[:most]]

    def centre(way):
        return mid_inside(ring_of('Riberi', way))
    if 'Teatro' in names:
        nt.reset()
        a, fit, h, f = theatre()
        assert not h.closed_rooms(), h.closed_rooms()
        done((a, fit), 'Teatro_Ragazzi')
        ring = [f.world(*p) for p in [(0, 0), (12.3, 0), (12.3, -8.5), *FENCE[::-1], (0, Y_END)]]
        rows[a.name] = (dict(where(f), hides='TeatroRagazzi', replaces=[mid_inside(DATA['Teatro_Ragazzi']['outline'][0])]),
                        dict(instances={}, lights=lit(f, h.lamps, 24), instead=[list(p) for p in ring], ownTrees=True, keepClear=[[*f.world(18.25, -5.0), 4.5]]))
        rows[fit.name] = (where(f), None)
        if not none:
            kit.light_scene([q[:5] for q in h.lamps])
            shot('Teatro_Ragazzi', (18, -25, 4), (68, 22, 24), 28, draft)
            shot('Teatro_Ragazzi_Hall', (14.7, -46, 5.5), (14.7, -24.0, 6.2), 20, draft)
            shot('Teatro_Ragazzi_Seats', (14.7, -28, 3.4), (12.5, -46.8, 2.9), 20, draft)
            shot('Teatro_Ragazzi_Foyer', (18.5, -17, 4.2), (6.4, -11.6, 2.1), 18, draft)
    if 'Riberi' in names:
        done_ = []
        for name in (*ROW1, *ROW2):
            nt.reset()
            a, fit, h, f, _far = pavilion(name)
            assert not h.closed_rooms(), (name, h.closed_rooms())
            done((a, fit), 'Riberi_Pavilion_' + name)
            rows[a.name] = (dict(where(f), hides='RiberiPavilion' + name, replaces=[centre({**ROW1, **ROW2}[name])]), dict(instances={}, lights=lit(f, h.lamps, 14)))
            rows[fit.name] = (where(f), None)
            done_.append(name)
            if not none and name == 'A':
                kit.light_scene([q[:5] for q in h.lamps])
                shot('Riberi_Pavilion_Room', (12, -14, Z + 1.4), (9.3, -10.0, Z + 1.65), 16, draft)
                shot('Riberi_Pavilion_Corridor', (7.6, -40, Z + 1.4), (7.6, -6.6, Z + 1.65), 20, draft)
        nt.reset()
        a, fit, h, f = chapel()
        assert not h.closed_rooms(), h.closed_rooms()
        done((a, fit), 'Riberi_Chapel')
        rows[a.name] = (dict(where(f), hides='RiberiChapel', replaces=[centre(w) for w in ('425273135', '425273125', '425273100', '425273102')]), dict(instances={}, lights=lit(f, h.lamps, 10)))
        rows[fit.name] = (where(f), None)
        if not none:
            kit.light_scene([q[:5] for q in h.lamps])
            shot('Riberi_Chapel', (2, -7.75, 3), (34, -28, 10), 30, draft)
            shot('Riberi_Chapel_Inside', (-6, -7.75, 2.2), (8.2, -6.6, 2.2), 18, draft)
        nt.reset()
        a, f = command()
        done((a,), 'Riberi_Command')
        rows[a.name] = (dict(where(f), hides='RiberiCommand', replaces=[centre(w) for w in ('425273138', '425273097', '425273062')]), None)
        if not none:
            kit.light_scene([])
            shot('Riberi_Command', (10, -52, 5), (52, -14, 5), 24, draft)
    if 'Riberi' in names or 'Galleries' in names:
        nt.reset()
        a, f, lamps, _steps = galleries()
        b, _f, trees, posts, gates = grounds()
        done((a, b), 'Riberi_Galleries')
        rows[a.name] = (dict(where(f), hides='RiberiGallery', replaces=[centre(g) for g in GALLERIES]), dict(instances={}, lights=lit(f, lamps, 12)))
        rows[b.name] = (where(f), dict(instances=trees, lights=lit(f, posts, 8), instead=kit.shrink(DATA['Riberi']['outline'][0], 1.0), ownTrees=True, keepClear=[[*g, 4.0] for g in gates]))
        if not none:
            for name in ROW1:
                m = pavilion(name)
                x, y = f.xy(m[3].o)
                m[0].place((x, y, 0))
            kit.light_scene([])
            shot('Riberi_Galleries', (34, 1, 3.2), (8, 22, 2.2), 24, draft)
            shot('Riberi_Above', (45, -22, 2), (100, 62, 42), 26, draft)
            shot('Riberi_Gallery_Inside', (40, 1.5, Z + 1.5), (17.5, 1.6, Z + 1.65), 20, draft)
    if 'Kirkeby' in names:
        at, t = [657.36, -645.77], math.radians(24.3)
        nt.reset()
        a = kirkeby()
        done((a,), 'Opera_per_Torino')
        rows[a.name] = (dict(at=at, front=[round(-math.sin(t), 4), round(math.cos(t), 4)]), dict(instances={}, lights=[], keepClear=[[*at, 14.0]]))
        if not none:
            kit.light_scene([])
            shot('Opera_per_Torino', (0, 0, 2.6), (19, -14, 1.8), 26, draft)
    if not draft:
        kit.write(rows)
        if len(names) == 3:
            nt.write_qa('A7_Public_Places', report)


def mid_inside(ring):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    pts = [(min(xs) + (max(xs) - min(xs)) * i / 40, min(ys) + (max(ys) - min(ys)) * j / 40) for i in range(1, 40) for j in range(1, 40)]
    return [round(v, 2) for v in max((p for p in pts if kit.inside(p, ring)), key=lambda p: kit.edge_dist(p, ring))]


if __name__ == '__main__':
    main()
