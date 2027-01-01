"""Scuola di Management ed Economia, corso Unione Sovietica 218 bis (the Poveri Vecchi palace, 1887): outside and in (A7).

    blender --background --python art/tools/build_sme.py       (-- View [View]: only those pictures; -- none: only the files)
    node tools/export_gltf.mjs                          (afterwards: hides the generated blocks, opens the ground)

What is real (sources in art/refs/README.md): outlines and position are OpenStreetMap ways 106487366, -67, -69 and
1287311511; bays of 4.48 m, storeys of 7.16 m, the arrangement of corridors, rooms and great stairs come from Crescentino
Caselli's drawings of 1883 (plans, elevations, sections at 1:200). From photos, looked at and never copied: brick fronts with
fields of rough stone, tall windows with an upper light and one large arched window per floor, pediments, dormers, the
central pavilion with its raised lantern and the lettering, the hall with granite columns and mosaic floor, the corridor of
busts, the glass block with printed arches at the back of the north wing (A. Bruno), and in the new building (2009) the green
roof, the glazed corridor that goes down between white walls with galleries above, the old round cistern, the rear front with
steel forks, the large rooms with orange seats, slate boards and a band of colour. Names, storeys and seats of the rooms are
the university's: basement 01, 02 (232 each) and the library, ground floor 03-08, Jona (401) and the bar, first floor Onida,
Stanford and four computer rooms, third floor 09-12 and Castellino, fifth floor two small rooms and one with computers; in the
new building four rooms of 424, Magna (272), Rosa (140), Azzurra (132), Torino, Biella, Cuneo and the cafeteria.

Invented, because no source gives it: which room is behind which door, the size of all rooms but the six on the ground floor of
the old wing, seats of 06, 07, 09, 11, 12 and of the small rooms, every measure inside the new building (its storeys are 3.45 and
4.1 m apart here) and where its stairs are, the stairs of the old wing with their second flight on the east side, the floor of the
Jona room, signs, furniture, what is lit, doors that stand open. The three large lecture rooms with sponsors' names only carry
their colour. Offices (all of the second and fourth floor, part of the others), the church, the Bruno floors, the second north
wing (CSI Piemonte) and the south half (health service) are closed: behind those doors and dark windows there is nothing. Busts and
statues portray nobody. No people, no advertising. A real place: scenery only, never the target of a crime.

Frame: x along the front (towards the north), y away from the corso, z = 0 the street; the pivot is on the axis of the central
pavilion, on its front. All meshes share it. The lamps are in art/placements.json (`props`).
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from build_circolo_stampa import bar, face, flat, span  # noqa: E402
from build_san_marino_11 import text as letters  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402
from sme_parts import *  # noqa: E402,F401,F403
from sme_parts import (  # noqa: E402
    BLACK, BRICK, CREAM, DARK, GLASS, GREY, LIGHT, LUSERNA, PLASTER, PLY, RESIN, STONE, WHITE, WOOD, Room, contour, dormers,
    dress, flight, floor, gable, hole, lamp, order_holes, pane, patch, rail, rect, seats, sill, solid, teacher, upright, vault, wall)

OUTER, WING, POLO, SEATS = 'SM_SME', 'SM_SME_Wing', 'SM_SME_Polo', 'SM_SME_Seats'
O = (1468.0, 1174.0)
C = (1782.89 - O[0], 2214.03 - O[1])  # pivot [east, south]
FRONT = (0.78397, 0.6208)
ALONG = (FRONT[1], -FRONT[0])  # the model's +X

GRANITE, MOSAIC, GRASS, BLUE = 'M_Marble_White', 'M_Mosaic_Marble', 'M_Grass_Park', 'M_Paint_Blue'
RED, GREEN, YELLOW = 'M_Paint_Red', 'M_Paint_Green', 'M_GTT_Yellow'
BRONZE_GLASS, MAROON, CONCRETE, PAVING = 'M_Glass_Bronze', 'M_Paint_Maroon', 'M_Concrete_Stadium', 'M_Paving_Blocks'

F0, ORDER, STOREY = 1.2, 7.16, 3.58
ORDERS = [F0 + ORDER * i for i in range(4)]     # floors of the great orders, the last is the attic
LEVEL = {-1: -3.3, **{i: F0 + STOREY * i for i in range(6)}}  # floors of the old wing: basement, ground, 1-5
CEILING = {-1: 0.88, **{i: F0 + STOREY * (i + 1) - 0.3 for i in range(6)}}

# ---- the old wing ----
NX0, NX1, NY0, NY1 = 59.4, 95.1, 12.1, 89.8     # outside
T = 0.7
IX0, IX1, MID = NX0 + T, NX1 - T, (NX0 + NX1) / 2
CW, CE = MID - 2.15, MID + 2.15                 # the corridor's faces
WT = 0.45                                       # inner walls
BAND = {'F': (NY0 + T, 19.2), 'C1': (19.6, 24.2), 'G': (24.65, 34.4), 'S': (34.85, 39.45), 'A': (39.9, 57.65), 'C2': (58.1, 62.0),
        'B': (62.45, 80.2), 'C3': (80.65, 85.2)}
PILLAR = {'A': 48.8, 'B': 71.3}
SIDE_BAYS = [14.9, 21.9, 27.1, 31.9, 37.1, 42.1, 46.5, 51.1, 55.5, 60.05, 64.6, 69.0, 73.6, 78.0, 82.9, 87.4]
FRONT_BAYS = [MID - 14.6, MID - 9.9, MID - 5.2, MID, MID + 5.2, MID + 9.9, MID + 14.6]
FAR = 10.1                                      # the stairs' far wall, from the corridor's face

# (floor, band, side): name on the door, seats, kind. What is missing is a closed door.
ROOMS = {
    (-1, 'A', -1): ('AULA 01', 232, 'class'), (-1, 'B', -1): ('AULA 02', 232, 'class'),
    (-1, 'A', 1): ('BIBLIOTECA BEM', 0, 'library'), (-1, 'B', 1): ('BIBLIOTECA', 0, 'library'),
    (0, 'F', -1): ('PORTINERIA', 0, 'desk'), (0, 'F', 1): ('BAR', 0, 'bar'),
    (0, 'G', -1): ('AULA 03', 98, 'class'), (0, 'G', 1): ('AULA 04', 95, 'class'),
    (0, 'A', -1): ('AULA 05', 100, 'class'), (0, 'A', 1): ('AULA 06', 98, 'class'),
    (0, 'B', -1): ('AULA 07', 98, 'class'), (0, 'B', 1): ('AULA 08', 90, 'class'),
    (1, 'F', -1): ('AULA STANFORD', 24, 'class'), (1, 'F', 1): ('AULA ONIDA', 42, 'class'),
    (1, 'G', -1): ('SALA STUDIO', 0, 'study'),
    (1, 'A', -1): ('INFORMATICA A', 32, 'pc'), (1, 'A', 1): ('INFORMATICA B', 30, 'pc'),
    (1, 'B', -1): ('INFORMATICA C', 30, 'pc'), (1, 'B', 1): ('INFORMATICA D', 28, 'pc'),
    (3, 'G', -1): ('AULA CASTELLINO', 70, 'class'), (3, 'G', 1): ('SALA STUDIO', 0, 'study'),
    (3, 'A', -1): ('AULA 09', 98, 'class'), (3, 'A', 1): ('AULA 10', 100, 'class'),
    (3, 'B', -1): ('AULA 11', 98, 'class'), (3, 'B', 1): ('AULA 12', 98, 'class'),
    (5, 'F', -1): ('AULETTA 1', 24, 'class'), (5, 'F', 1): ('AULETTA 2', 24, 'class'),
    (5, 'G', -1): ('INFORMATICA E', 25, 'pc'),
}
STEPS_FRONT = 8

# ---- the front building: hall, corridor of the busts, great stairs ----
HALL = 12.4                                     # half width of the hall
KY0, KY1 = 19.6, 23.4                           # the corridor
UP = F0 + ORDER
SCALA = (13.6, 28.9, 14.8, 19.2)                # great stairs, mirrored
KEND = 30.9                                     # end of the corridor to the south, end of the stairs' landing
POLO_DOOR = 38.0

# ---- the new building ----
P0, L1, L2 = 0.15, -3.3, -7.4                   # entrance and galleries, bottom of the ramps, lowest floor
PX0, PX1, PM = 16.9, 59.2, 38.0
G0, G1, R0, R1 = 33.5, 42.5, 36.0, 40.0         # corridor walls, edges of the ramp
HY = ((26.0, 53.0), (62.0, 89.0))               # the large rooms, along y
MEET = (50.0, 65.0)                             # the floor between the ramps
WELL = (37.0, 39.0, 52.4, 59.9)                 # stairs down in the middle of it
CIST, CR = (38.0, 97.0), 6.4                    # the cistern
PROOF = 4.4                                     # flat roof
TAIL = [(22.8, 89.0), (22.8, 105.6), (31.6, 105.6), (31.6, 129.6), (62.4, 129.6), (62.4, 121.2), (57.4, 117.4), (57.4, 97.0), (59.2, 92.6), (59.2, 89.0)]
BIG = {(0, -1): ('AULA ROSSA', RED), (0, 1): ('AULA BLU', BLUE), (1, -1): ('AULA VERDE', GREEN), (1, 1): ('AULA GIALLA', YELLOW)}
SMALL = {(0, -1): ('AULETTA TORINO', 20), (1, -1): ('AULETTA BIELLA', 20), (0, 1): ('AULETTA CUNEO', 20), (1, 1): ('SALA STUDIO', 16)}
LOW = {(1, -1): ('AULA ROSA', 140), (1, 1): ('AULA AZZURRA', 132), (0, -1): ('CAFFETTERIA', 0), (0, 1): ('SALA STUDIO', 0)}
MAGNA = (34.0, 60.0, 107.5, 128.8)
# ---- Bruno's glass block, with the Jona room in its base ----
BX0, BX1, BY0, BY1 = 60.6, 93.5, 93.2, 111.5
JDROP = 0.1                                     # each row of the Jona room lower than the one behind

LAMPS = []                                      # x, y, z, candelas, reach
STOPS = {}                                      # name of a room -> way in, from the corridor


def world(x, y):
    """The model's x, y -> [east, south]."""
    return C[0] + ALONG[0] * x - FRONT[0] * y, C[1] + ALONG[1] * x - FRONT[1] * y


def text(a, body, size, at, look, mat):
    letters(a, body, size, at, look, mat, smooth=2)


def sign(a, body, at, look, size=0.2):
    """Name of a room on a white board over its door."""
    t = (-look[1], look[0])
    w = len(body) * size * 0.36 + 0.15
    p, q = (at[0] - t[0] * w, at[1] - t[1] * w), (at[0] + t[0] * w, at[1] + t[1] * w)
    bar(a, p, q, at[2] - size * 0.85, at[2] + size * 0.85, 0.04, WHITE)
    text(a, body, size, (at[0] + look[0] * 0.03, at[1] + look[1] * 0.03, at[2]), (*look, 0), BLUE)


def light(x, y, z, cd, reach):
    LAMPS.append((x, y, z, cd, reach))


# ---------------------------------------------------------------- the old wing

def open_floor(f, band, side):
    """Is there a room (or a corridor) behind the windows of this stretch?"""
    if band in ('C1', 'C2', 'C3'):
        return True
    return (f, band, side) in ROOMS


def band_of(y):
    return next((b for b, (y0, y1) in BAND.items() if y0 <= y <= y1), None)


def wing_shell(a):
    """The four fronts: three orders of 7.16 m on a base, each with the windows of two storeys."""
    def state(order, band, side):
        return tuple('open' if open_floor(2 * order + k, band, side) else 'dark' for k in (0, 1))
    # base and basement
    small = [hole(0, 1.3, 0.2, 0.75, 'open', 0, 2)]
    for side, p, q in ((1, (NX1, NY0), (NX1, NY1)), (-1, (NX0, NY1), (NX0, NY0))):
        def s(y, side=side):
            return y - NY0 if side > 0 else NY1 - y
        near = 39.8 if side > 0 else 24.2  # what stands against the wing: the link to the next one, the front building
        holes = [dict(small[0], c=s(y)) for y in SIDE_BAYS if band_of(y) in ('A', 'B', 'C2') and y > near and side > 0]
        wall(a, p, q, L1, F0, holes, LUSERNA, PLASTER, T)
        for k in range(3):
            z, holes, bays = ORDERS[k], [], []
            for y in SIDE_BAYS:
                band = band_of(y)
                free = k == 2 or y > near
                wide = band in ('C1', 'C2', 'C3')
                if free:
                    bays.append((s(y), wide))
                    holes += order_holes(s(y), z, state(k, band, side) if band else ('dark', 'dark'), wide, k == 0)
                elif side < 0 and band == 'C1' and k < 2:  # the corridors of the front building
                    holes.append(hole(s((KY0 + KY1) / 2), KY1 - KY0 - 0.1, z, z + 3.1, 'gap'))
            wall(a, p, q, z, ORDERS[k + 1], holes, BRICK, PLASTER, T)
            lim = [(NX1 if side > 0 else NX0, y) for y in ((NY0 if k == 2 else near), NY1)]
            off = s(lim[0][1]) if side > 0 else 0
            dress(a, *(lim if side > 0 else lim[::-1]), sorted((c - off, w) for c, w in bays), z, ORDERS[k + 1], k == 0, brackets=k == 2)
    # front
    p, q = (NX0, NY0), (NX1, NY0)
    wall(a, p, q, L1, F0, [], LUSERNA, PLASTER, T)
    for k in range(3):
        z, holes = ORDERS[k], []
        for x in FRONT_BAYS:
            if x < 62.5 and k < 2:
                continue  # the front building covers this corner
            if x == MID and k == 0:
                holes.append(hole(x - NX0, 3.3, z, z + 6.2, 'door', 1.65, 4))
            elif x == MID:
                holes += order_holes(x - NX0, z, ('open', 'open'), True)
            else:
                holes += order_holes(x - NX0, z, state(k, 'F', -1 if x < MID else 1), False, k == 0)
        wall(a, p, q, z, ORDERS[k + 1], holes, BRICK, PLASTER, T)
        dress(a, p, q, [(x - NX0, x == MID) for x in FRONT_BAYS], z, ORDERS[k + 1], k == 0, brackets=k == 2)
    # back: the bricked-up arches of the loggia, the passage to the glass block
    p, q = (NX1, NY1), (NX0, NY1)
    way = [hole(NX1 - MID, 4.3, F0, F0 + 3.2, 'gap')]
    wall(a, p, q, L1, F0, [], LUSERNA, None, T)
    for k in range(3):
        wall(a, p, q, ORDERS[k], ORDERS[k + 1], way if k == 0 else [], BRICK, None, T)
        dress(a, p, q, [(2.9 + 4.98 * i, False) for i in range(7)], ORDERS[k], ORDERS[k + 1], rubble=False, brackets=k == 2)
        for i in range(7):
            if k or i != 3:
                pane(a, NX1 - 2.9 - 4.98 * i, 3.3, ORDERS[k] + 0.7, ORDERS[k] + 6.2, NY1, 1, 1.65, 4, (0.25, 0.5, 0.7), 'M_Panel_Dark')
    top = ORDERS[3]
    gable(a, NX0, NX1, NY0, NY1, top + 0.6, 6.6, 'y', 1.1)
    dormers(a, NX0, NX1, NY0, NY1, top + 0.6, 6.6, 'y', 4.6)
    for y, out in ((NY0, -1), (NY1, 1)):
        pane(a, MID, 3.4, top + 1.5, top + 5.2, y, out, 1.7, 6, (0.2, 0.4, 0.6))
        for d in (-5.2, 5.2):
            pane(a, MID + d, 1.5, top + 1.5, top + 3.5, y, out, 0.75, 2, (0.5,))
    flat(a, rect(NX0, NX1, NY0, NY1), top + 0.05, CONCRETE)
    # steps, name and flags at the entrance
    sill(a, (MID - 1.65, MID + 1.65), (NY0 - 0.03, NY0 + T + 0.02), F0)
    n, tread = STEPS_FRONT, 0.34
    y = NY0 - 0.02 - 1.6
    span(a, (MID - 4.2, MID + 4.2), (y, NY0 - 0.02), (0, F0), LUSERNA, True)
    flight(a, (MID - 4.2, MID + 4.2), (y - n * tread, y), 0.0, F0, n, tread, 'y', under=LUSERNA)
    for s in (-1, 1):
        rail(a, [(MID + s * 4.1, y - n * tread, 0.0), (MID + s * 4.1, y, F0), (MID + s * 4.1, NY0 - 0.2, F0)], step=0.3)
    text(a, 'SCUOLA DI MANAGEMENT ED ECONOMIA', 0.42, (MID, NY0 - 0.34, ORDERS[1] - 0.33), (0, -1, 0), DARK)
    for d, cloth in ((-1.3, (BLUE,) * 3), (0, (GREEN, WHITE, RED)), (1.3, (WHITE,) * 3)):
        z = ORDERS[1] + 0.35
        a.tube([(MID + d, NY0 - 0.1, z), (MID + d, NY0 - 2.0, z + 2.0)], 0.03, WHITE, seg=6)
        for i, m in enumerate(cloth):
            x0 = NY0 - 1.9 + 0.38 * i
            face(a, [(MID + d, x0, z + 1.9 - 0.4 * i), (MID + d, x0 + 0.38, z + 1.5 - 0.4 * i), (MID + d + 0.12, x0 + 0.38, z - 0.4 - 0.25 * i), (MID + d + 0.12, x0, z - 0.15 - 0.25 * i)], (1, 0, 0), m)
            face(a, [(MID + d, x0, z + 1.9 - 0.4 * i), (MID + d, x0 + 0.38, z + 1.5 - 0.4 * i), (MID + d + 0.12, x0 + 0.38, z - 0.4 - 0.25 * i), (MID + d + 0.12, x0, z - 0.15 - 0.25 * i)], (-1, 0, 0), m)


def side_x(side, d):
    """Distance d from the corridor's face, on the west (-1) or east (1) side."""
    return CW - d if side < 0 else CE + d


def wing_floor(a, ch, f):
    """One storey: slab, corridor, rooms, stairs."""
    z, top = LEVEL[f], CEILING[f]
    end = BAND['C3'][1]
    stair_holes = []
    for side in (-1, 1):
        if side > 0:
            x0, x1 = CE + 1.6, CE + FAR
        else:
            x0, x1 = CW - FAR, CW - 1.6
        stair_holes.append(rect(x0, x1, *BAND['S']))
    outline = rect(IX0, IX1, BAND['F'][0], NY1 - T if f == 0 else end)
    floor(a, outline, stair_holes if f >= 0 else [], z, RESIN if f else MOSAIC, 0.3 if f >= 0 else 0.25, PLASTER if f >= 0 else None)
    s0, s1 = BAND['S']
    xs = (IX0, IX1)
    if f < 0:
        solid(a, xs, (outline[0][1], outline[2][1]), (z - 0.3, z))
    else:
        solid(a, xs, (outline[0][1], s0), (z - 0.3, z))
        solid(a, xs, (s1, outline[2][1]), (z - 0.3, z))
        solid(a, (CW - 1.6, CE + 1.6), (s0, s1), (z - 0.3, z))
    if f == 5:
        flat(a, rect(IX0, IX1, BAND['F'][0], end), top, PLASTER, down=True)
    # end wall of the corridor
    if f != 0:
        wall(a, (IX0, end), (IX1, end), z, top, [hole(MID - IX0, 2.6, z + 0.9, z + 2.6, 'dark', 0.5, 4)], PLASTER, None, 0.3)
    else:
        for x, k in ((CW, 1), (CE, -1)):
            bar(a, (x - 0.1 * k, end), (x - 0.1 * k, BY0), z, top, 0.2, PLASTER, True)
        wall(a, (IX0, end), (CW, end), z, top, [], PLASTER, None, 0.3)
        wall(a, (CE, end), (IX1, end), z, top, [], PLASTER, None, 0.3)
    # walls along the corridor
    for side in (-1, 1):
        for band in ('F', 'G', 'S', 'A', 'B'):
            y0, y1 = BAND[band]
            # the wall reaches the axis of the cross walls
            lo, hi = y0 - (0.4 if band != 'F' else 0), y1 + 0.4
            if band == 'S':
                lo, hi = y0 - 0.05, y1 + 0.05
            x = CW if side < 0 else CE
            p, q = ((x, lo), (x, hi)) if side < 0 else ((x, hi), (x, lo))

            def s(y, lo=lo, hi=hi, side=side):
                return y - lo if side < 0 else hi - y
            room = ROOMS.get((f, band, side))
            if band == 'S':
                wall(a, p, q, z, top, [hole(s((y0 + y1) / 2), 4.3, z, z + 2.9 if f >= 0 else z + 3.4, 'gap', 0.6)], PLASTER, PLASTER, WT)
                continue
            doors = {'F': [16.9], 'G': [32.9], 'A': [41.4, 56.1], 'B': [63.9, 78.7]}[band]
            if room and band in 'AB' and room[1] == 0 and room[2] != 'library':
                doors = doors[:1]
            kind = 'gap' if room else 'leaf'
            holes = [hole(s(y), 1.5 if room else 1.1, z, z + 2.35, kind) for y in doors]
            if room and room[2] in ('desk', 'bar'):
                holes = [hole(s(16.0), 3.6, z, z + 2.7, 'gap')]
            wall(a, p, q, z, top, holes, PLASTER, PLASTER, WT, skirt='M_Plaster_Grey')
            if room:
                look = (1, 0) if side < 0 else (-1, 0)
                for y in (doors if room[2] not in ('desk', 'bar') else [16.0]):
                    sign(ch, room[0], (x + look[0] * 0.03, y, z + (2.62 if room[2] not in ('desk', 'bar') else 2.92)), look, 0.17)
    # walls across
    for side in (-1, 1):
        x0, x1 = (IX0, CW - WT) if side < 0 else (CE + WT, IX1)
        for lo, hi in (('F', 'C1'), ('C1', 'G'), ('G', 'S'), ('S', 'A'), ('A', 'C2'), ('C2', 'B'), ('B', 'C3')):
            y0, y1 = BAND[lo][1], BAND[hi][0]
            if f == -1 and side > 0 and 'C2' in (lo, hi):
                holes = [hole((x1 - x0) / 2, 7.0, z, z + 3.3, 'gap', 0.9)]  # the library goes on
            else:
                holes = []
            wall(a, (x0, y0), (x1, y0), z, top, holes, PLASTER, PLASTER, y1 - y0)
    if f == -1:  # the library's own side of the cross corridor
        wall(a, (CE, BAND['C2'][1] + 0.4), (CE, BAND['C2'][0] - 0.4), z, top, [], PLASTER, PLASTER, WT)
    for y in ([22.0, 29.5, 37.0, 44.5, 52.0, 60.0, 67.0, 74.5, 82.5] + ([15.5] if f == 0 else [])):
        lamp(a, MID, y, top)
    for y in (22.0, 37.0, 52.0, 67.0, 82.0) if f in (0, 1, 3, 5, -1) else (22.0, 45.0, 60.0, 78.0):
        light(MID, y, top - 0.5, 34, 11)
    for side in (-1, 1):
        for band in ('C2', 'C3'):
            if f == -1 and side > 0 and band == 'C2':
                continue
            y = sum(BAND[band]) / 2
            nook(a, ch, side, y, z, top)
    for side in (-1, 1):
        for band in 'FGAB':
            room = ROOMS.get((f, band, side))
            if room:
                wing_room(a, ch, f, band, side, room, z, top)
        stair_room(a, f, side)


def nook(a, ch, side, y, z, top):
    """The end of a cross corridor: benches and a table under the large window."""
    x = side_x(side, 9.0)
    for d in (-1, 1):
        x0 = x + 2.4 * d
        table(a, ch, (x0, y), z, 1.6, 0.8, 4)
    lamp(a, x, y, top, 1.4, 0.3)


def table(a, ch, at, z, w, d, n, hard=True):
    x, y = at
    span(ch, (x - w / 2, x + w / 2), (y - d / 2, y + d / 2), (z + 0.71, z + 0.75), PLY)
    for i in (-1, 1):
        for j in (-1, 1):
            a.box((0.05, 0.05, 0.71), (x + i * (w / 2 - 0.08), y + j * (d / 2 - 0.08), z + 0.355), BLACK)
    for i in range(n // 2):
        u = x + (i - (n // 2 - 1) / 2) * (w / max(1, n // 2))
        for s in (-1, 1):
            chair_at(ch, (u, y + s * (d / 2 + 0.1)), z, s)
    if hard:
        solid(a, (x - w / 2, x + w / 2), (y - d / 2 - 0.35, y + d / 2 + 0.35), (z, z + 0.8))


def chair_at(ch, p, z, s):
    from sme_parts import chair
    r = Room(p[0] - 1, p[0] + 1, p[1] - 1, p[1] + 1, (0, -s))
    chair(ch, r, 0, 1.0, z)


def shelf(a, x, y, z, w, axis='y', h=1.95, colours=(MAROON, BLUE, GREEN, 'M_Cloth_Beige', DARK)):
    """Two-sided bookcase w long, with rows of books."""
    def b(u, v, zz, mat, hard=False):
        span(a, *((x + v[0], x + v[1]) if axis == 'y' else (x + u[0], x + u[1]), (y + u[0], y + u[1]) if axis == 'y' else (y + v[0], y + v[1])), zz, mat, hard)
    for u in (-w / 2, 0, w / 2):
        b((u - 0.02, u + 0.02), (-0.3, 0.3), (z, z + h), GREY)
    b((-w / 2, w / 2), (-0.02, 0.02), (z, z + h), GREY)
    for i in range(6):
        k = z + 0.1 + (h - 0.15) / 5 * i
        b((-w / 2, w / 2), (-0.3, 0.3), (k - 0.02, k), GREY)
        if i < 5:
            for s in (-1, 1):
                u = -w / 2 + 0.04
                j = i * 2 + (s > 0)
                while u < w / 2 - 0.3:
                    d = 0.35 + 0.17 * ((j * 7) % 4)
                    b((u, min(u + d, w / 2 - 0.05)), sorted((s * 0.05, s * 0.24)), (k, k + 0.22 + 0.03 * (j % 3)), colours[j % len(colours)])
                    u, j = u + d + 0.02, j + 1
    b((-w / 2, w / 2), (-0.3, 0.3), (z, z + h), None, True)


def wing_room(a, ch, f, band, side, room, z, top):
    name, count, kind = room
    y0, y1 = BAND[band]
    x0, x1 = (IX0, CW - WT) if side < 0 else (CE + WT, IX1)
    cx = (x0 + x1) / 2
    door = {'F': 16.9, 'G': 32.9, 'A': 41.4, 'B': 78.7}[band]
    inside = side_x(side, WT + 0.75)
    ks = (0,) if band in 'FG' else (-1, 1)
    for k in ks:
        for d in (-3.6, 3.6):
            lamp(a, cx + d, (y0 + y1) / 2 + k * 4.4, top - (0.9 if f == -1 else 0), 0.3, 2.4)
        light(cx, (y0 + y1) / 2 + k * 4.4, top - (1.1 if f == -1 else 0.5), 46 if band in 'AB' else 40, 12)
    if f == -1:  # the cellars keep their vaults, three by four on the two pillars; a blue strip in the library
        w = (x1 - x0) / 3
        for i in range(3):
            vault(a, x0 + w * i, x0 + w * (i + 1), y0, y1, 1, 4, top - 1.0, top - 0.02, BLUE if kind == 'library' and i == 1 else PLASTER, n=6)
    if band in 'AB':
        for d in (-2.43, 2.43):  # the two pillars of 1883
            span(a, (cx + d - 0.28, cx + d + 0.28), (PILLAR[band] - 0.28, PILLAR[band] + 0.28), (z, top), PLASTER, True)
            span(a, (cx + d - 0.31, cx + d + 0.31), (PILLAR[band] - 0.31, PILLAR[band] + 0.31), (z, z + 1.1), 'M_Plaster_Grey')
    if kind in ('class', 'pc'):
        if band == 'F':
            r = Room(x0, x1, y0, y1, (side, 0))  # the board at the far end, towards the side street
            teacher(a, r, z, high=top - z)
            seats(ch, a, r, z, count, 0.62, 1.1, 3.5, 1, 1.0)
            STOPS[name] = (f, [(MID, door), (inside, door), (side_x(side, WT + 2.2), door)])
            return
        board = (0, 1) if band == 'A' else (0, -1)
        r = Room(x0, x1, y0, y1, board)
        teacher(a, r, z, high=top - z)
        pil = None if band == 'G' else (y1 - PILLAR[band] if band == 'A' else PILLAR[band] - y0)
        if kind == 'pc':
            seats(ch, a, r, z, count, 0.95, 1.5, 3.6, 2, 1.3, 1.6, pil, pc=True)
        elif count > 150:
            seats(ch, a, r, z, count, 0.585, 0.96, 3.2, 2, 1.2, 1.5, pil)
        elif band == 'G':
            seats(ch, a, r, z, count, 0.585, 0.94, 3.2, 2, 1.2, 1.5)
        else:
            seats(ch, a, r, z, count, 0.72, 1.3, 3.4, 2, 1.2, 1.5, pil)
        far = y0 + 1.0 if board[1] < 0 else y1 - 1.0
        STOPS[name] = (f, [(MID, door), (inside, door), (inside, (y0 + y1) / 2), (inside, far)])
    elif kind == 'study':
        for i in range(3):
            for j in (-1, 1):
                table(a, ch, (cx - 4 + 4 * i, (y0 + y1) / 2 - 0.5 + 2.0 * j), z, 2.6, 0.9, 6)
        STOPS[name + ' {}'.format(f)] = (f, [(MID, door), (inside, door)])
    elif kind == 'library':
        for i in range(3):
            for j in range(4):
                y = y0 + (2.2, 5.4, 11.9, 14.8)[j]
                shelf(ch, cx - 3.6 + 4.3 * i, y, z, 2.6)
                solid(a, (cx - 3.9 + 4.3 * i, cx - 3.3 + 4.3 * i), (y - 1.3, y + 1.3), (z, z + 1.95))
        for i in range(2):
            table(a, ch, (cx - 5.2 + 10.4 * i, PILLAR[band]), z, 1.8, 1.0, 4)
        if band == 'A':
            y = y0 + 1.35
            span(ch, (CE + 3.4, CE + 7.8), (y + 0.0, y + 0.6), (z, z + 1.05), WOOD)
            solid(a, (CE + 3.4, CE + 7.8), (y, y + 0.6), (z, z + 1.05))
            text(ch, 'BEM', 0.6, (CE + 5.6, y - 0.012, z + 0.52), (0, -1, 0), RED)
        way = [(MID, door), (inside, door), (inside, PILLAR[band])]
        STOPS[name] = (f, way + ([(inside, 57.0), (cx, 57.0), (cx, 63.2)] if band == 'A' else []))
    elif kind == 'desk':
        y = 16.0
        span(a, (CW - WT - 2.9, CW - WT - 2.3), (13.4, 18.4), (z, z + 1.05), WOOD, True)
        span(a, (CW - WT - 3.0, CW - WT - 2.2), (13.3, 18.5), (z + 1.05, z + 1.1), BLACK)
        shelf(a, IX0 + 0.6, 16.0, z, 4.5)
        STOPS[name] = (f, [(MID, y), (CW - WT - 1.3, y)])
    elif kind == 'bar':
        y = 16.0
        span(a, (CE + 6, CE + 13.4), (17.3, 17.9), (z, z + 1.05), WOOD, True)
        span(a, (CE + 5.9, CE + 13.5), (17.2, 18.0), (z + 1.05, z + 1.1), BLACK)
        span(a, (CE + 6, CE + 13.4), (19.0, 19.2), (z + 0.9, z + 2.4), DARK)
        for i in range(12):
            a.cyl(0.05, 0.3, (CE + 6.6 + 0.55 * i, 18.95, z + 1.75), (GREEN, MAROON, WHITE)[i % 3], seg=8)
        a.box((0.9, 0.5, 0.45), (CE + 8, 17.6, z + 1.33), 'M_Paint_Silver', bevel=0.03)
        for i in range(3):
            table(a, ch, (CE + 5.6 + 3.2 * i, 14.6), z, 0.9, 0.8, 2)
        STOPS[name] = (f, [(MID, y), (CE + WT + 1.2, y), (CE + 4.4, 16.4), (CE + 9, 16.4)])


def stair_room(a, f, side):
    """Two flights between the corridor and a landing; what is behind the far wall is closed."""
    z, (y0, y1) = LEVEL[f], BAND['S']
    far, first = side_x(side, FAR), side_x(side, 1.6)
    top = LEVEL[f + 1] if f < 5 else CEILING[5]
    bar(a, (far + side * 0.1, y0), (far + side * 0.1, y1), z, top, 0.2, PLASTER, True)
    ym = (y0 + y1) / 2
    if f < 5:
        n = round((top - z) / 0.163 / 2)
        half, tread = (z + top) / 2, 0.3
        u1 = first + side * n * tread
        flight(a, (first, u1), (y0, ym - 0.1), z, half, n, tread, 'x')
        flight(a, (u1, first), (ym + 0.1, y1), half, top, n, tread, 'x')
        xs = sorted((u1, far))
        span(a, xs, (y0, y1), (half - 0.25, half), LUSERNA, True)
        flat(a, rect(*xs, y0, y1), half - 0.26, PLASTER, down=True)
        rail(a, [(first, ym - 0.06, z), (u1, ym - 0.06, half)], step=0.2)
        rail(a, [(u1, ym + 0.06, half), (first, ym + 0.06, top)], step=0.2)
        light(side_x(side, FAR - 1.2), ym, half + 2.2, 16, 9)
    else:
        rail(a, [(first, y0, z), (first, ym + 0.05, z)], step=0.2)  # nothing goes further up


def glass_block(a, ch):
    """Bruno's two cubes of printed glass on a concrete base; the Jona room is in the base."""
    z, base = F0, 4.75
    rows, seats_v = 9, 0.95
    low = z - JDROP * rows
    p = [(BX1, BY0), (BX1, BY1), (BX0, BY1), (BX0, BY0)]
    for i in range(3):
        wall(a, p[i], p[i + 1], 0, base, [], CONCRETE, PLASTER, 0.4)
    wall(a, p[3], p[0], 0, base, [hole(MID - BX0, 2.4, F0, F0 + 2.6, 'gap')], CONCRETE, PLASTER, 0.4)
    x0, x1, y0, y1 = BX0 + 0.4, BX1 - 0.4, BY0 + 0.4, BY1 - 0.4
    r = Room(x0, x1, y0, y1, (0, 1))
    v_end = r.depth - 3.4  # where the slope begins, from the board
    flat(a, [r.p(-r.width / 2, v_end), r.p(r.width / 2, v_end), r.p(r.width / 2, r.depth), r.p(-r.width / 2, r.depth)], z, RESIN)
    solid(a, (x0, x1), (y0, y0 + 3.4), (low - 0.3, z))
    flat(a, [r.p(-r.width / 2, 0), r.p(r.width / 2, 0), r.p(r.width / 2, v_end - rows * seats_v), r.p(-r.width / 2, v_end - rows * seats_v)], low, RESIN)
    solid(a, (x0, x1), (y0, y1), (low - 0.3, low))
    steps(a, r, v_end - rows * seats_v, seats_v, rows, low, JDROP)
    teacher(a, r, low, high=3.5)
    seats(ch, a, r, low + JDROP, 401, 0.55, seats_v, v_end - rows * seats_v + 0.55, 3, 1.2, 1.5, rise=JDROP)
    flat(a, rect(x0, x1, y0, y1), 4.4, PLASTER, down=True)
    r.bar(a, (-6, 6), (1.5, 7), (4.25, 4.33), PLY)
    for u in (-10, 0, 10):
        for v in (4, 9.5, 14.5):
            x, y = r.p(u, v)
            lamp(a, x, y, 4.24 if u == 0 and v == 4 else 4.4, 1.2, 1.2)
        x, y = r.p(u, 8)
        light(x, y, 3.6, 60, 14)
    STOPS['AULA JONA'] = (0, [(MID, 82), (MID, 92), (MID, BY0 + 1.6), (x0 + 0.6, BY0 + 1.6), (x0 + 0.6, BY1 - 2.0), (MID - 5, BY1 - 1.3 - 1.8)])
    sign(ch, 'AULA JONA', (MID, BY0 - 0.05, F0 + 2.85), (0, -1), 0.2)
    # above: two cubes, 7 m of glass bay by bay, a red slot between them
    top = 24.6
    solid(a, (BX0, BX1), (BY0, BY1), (base, top))
    a.box((BX1 - BX0, BY1 - BY0, 0.02), ((BX0 + BX1) / 2, (BY0 + BY1) / 2, base + 0.01), DARK)
    for bx0, bx1, h in ((BX0, MID - 1.1, top), (MID + 1.1, BX1, top)):
        ring = rect(bx0, bx1, BY0 + 0.1, BY1)
        for (px, py), (qx, qy) in zip(ring, ring[1:] + ring[:1]):
            out = (qy - py, px - qx)
            k = math.hypot(*out)
            n = (out[0] / k, out[1] / k)
            u = ((qx - px) / k, (qy - py) / k)

            def at(s, zz, o, px=px, py=py, u=u, n=n):
                return px + u[0] * s + n[0] * o, py + u[1] * s + n[1] * o, zz
            face(a, [at(0, base, 0), at(k, base, 0), at(k, h, 0), at(0, h, 0)], (*n, 0), BRONZE_GLASS)
            m = max(1, round(k / 3.8))
            for i in range(m):
                for j in range(3):
                    c, b = k * (i + 0.5) / m, base + 0.7 + j * 6.5
                    arch = contour(hole(c, k / m - 0.9, b, b + 5.6, 'dark', (k / m - 0.9) / 2))
                    face(a, [at(*v, 0.02) for v in arch], (*n, 0), GLASS)
            for i in range(2 * m + 1):
                s = k * i / m / 2
                face(a, [at(s - 0.03, base, 0.04), at(s + 0.03, base, 0.04), at(s + 0.03, h, 0.04), at(s - 0.03, h, 0.04)], (*n, 0), BLACK)
            for i in range(10):
                zz = base + (h - base) * i / 9
                face(a, [at(0, zz - 0.03, 0.05), at(k, zz - 0.03, 0.05), at(k, zz + 0.03, 0.05), at(0, zz + 0.03, 0.05)], (*n, 0), BLACK)
        flat(a, ring, h, 'M_Roof_Flat')
    span(a, (MID - 1.1, MID + 1.1), (BY0 + 0.8, BY1 - 1.2), (base, top - 0.4), MAROON)
    # the link behind the wing, closed above the passage
    span(a, (CW - 1.5, CE + 1.5), (NY1, BY0), (F0 + 3.3, 16), MAROON)
    solid(a, (CW - 1.5, CE + 1.5), (NY1, BY0), (F0 + 3.3, 16))
    for x, s in ((CW - 1.5, -1), (CE + 1.5, 1)):
        bar(a, (x - s * 0.1, NY1), (x - s * 0.1, BY0), 0, F0 + 3.3, 0.2, CONCRETE, True)
    flat(a, rect(CW, CE, BAND['C3'][1], BY0 + 0.4), F0 + 0.002, MOSAIC)
    solid(a, (CW - 1, CE + 1), (NY1 - T, BY0 + 0.45), (F0 - 0.3, F0))
    flat(a, rect(CW - 0.2, CE + 0.2, BAND['C3'][1], BY0), CEILING[0], PLASTER, down=True)
    lamp(a, MID, 89, CEILING[0], 0.3, 2)
    light(MID, 89.5, 3.6, 25, 10)


def steps(a, r, v0, dv, n, z, rise, mat=RESIN, wide=None):
    """Tiers of a lecture room: z at v0, one step up every dv."""
    w = (wide or r.width) / 2
    for i in range(n):
        v, h = v0 + dv * i, z + rise * (i + 1)
        flat(a, [r.p(-w, v), r.p(w, v), r.p(w, v + dv), r.p(-w, v + dv)], h, mat)
        face(a, [(*r.p(-w, v), h - rise), (*r.p(w, v), h - rise), (*r.p(w, v), h), (*r.p(-w, v), h)], (-r.back[0], -r.back[1], 0), GREY)
    end = v0 + dv * n
    a.collide_hull([(*r.p(s * w, v), h) for s in (-1, 1) for v, h in ((v0 - 0.05, z - 0.2), (v0, z), (end, z + rise * n), (end + 0.05, z + rise * n), (end + 0.05, z - 0.2))])


# ---------------------------------------------------------------- hall, busts, great stairs

def bust(a, x, y, z, look):
    """Portrait of nobody on a bracket."""
    t = (-look[1], look[0])
    cx, cy = x + look[0] * 0.25, y + look[1] * 0.25
    a.box((0.42 if t[0] else 0.3, 0.42 if t[1] else 0.3, 0.12), (cx, cy, z), GRANITE)
    a.lathe([(0.05, -0.3), (0.16, -0.06)], (x + look[0] * 0.18, y + look[1] * 0.18, z), GRANITE, seg=8)
    a.lathe([(0.12, 0.06), (0.1, 0.14), (0.2, 0.24), (0.24, 0.4), (0.18, 0.5), (0.075, 0.56), (0.075, 0.64), (0.115, 0.72), (0.12, 0.82), (0.08, 0.92), (0.0, 0.94)], (cx, cy, z), GRANITE, seg=10)
    a.box((0.05, 0.05, 0.07), (cx + look[0] * 0.12, cy + look[1] * 0.12, z + 0.77), GRANITE)


def statue(a, x, y, z):
    a.box((0.8, 0.8, 0.9), (x, y, z + 0.45), 'M_Luserna_Stone', bevel=0.03)
    a.lathe([(0.3, 0.9), (0.27, 1.3), (0.2, 1.75), (0.25, 2.1), (0.26, 2.3), (0.1, 2.42), (0.07, 2.48), (0.115, 2.56), (0.12, 2.68), (0.0, 2.8)], (x, y, z), GRANITE, seg=12)
    a.tube([(x - 0.24, y, z + 2.28), (x - 0.33, y - 0.1, z + 1.95), (x - 0.12, y - 0.3, z + 1.85)], 0.055, GRANITE, seg=6)
    a.tube([(x + 0.24, y, z + 2.28), (x + 0.34, y - 0.05, z + 1.95), (x + 0.3, y - 0.12, z + 1.6)], 0.055, GRANITE, seg=6)
    solid(a, (x - 0.4, x + 0.4), (y - 0.4, y + 0.4), (z, z + 2.8))


def front_inside(a, ch):
    """The hall behind the middle doors, the corridor along the courts on two floors, two great stairs."""
    z = F0
    spring, crown = z + 3.9, z + 6.3
    k0, k1 = -KEND, NX0 + T
    # floors
    floor(a, [(-HALL, 0.7), (HALL, 0.7), (HALL, SCALA[2]), (SCALA[1] + 2, SCALA[2]), (SCALA[1] + 2, KY0), (k1, KY0), (k1, KY1), (k0, KY1), (k0, SCALA[2]), (-HALL, SCALA[2])], [], z, MOSAIC, under=None)
    solid(a, (-60, NX0 + T), (-0.03, 24), (z - 1.15, z))
    for x in (-5.4, 0, 5.4):
        sill(a, (x - 1.45, x + 1.45), (-0.03, 0.72), z)
    for x, y, w, d in ((0, 9.5, 21, 15.5), (0, 9.5, 20.2, 14.7), (0, 9.5, 8.4, 8.4)):  # dark bands in the mosaic
        ring = rect(x - w / 2, x + w / 2, y - d / 2, y + d / 2)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            u = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized() * 0.09
            flat(a, [(p[0] - u.x - u.y, p[1] - u.y + u.x), (q[0] + u.x - u.y, q[1] + u.y + u.x), (q[0] + u.x + u.y, q[1] + u.y - u.x), (p[0] - u.x + u.y, p[1] - u.y - u.x)], z + 0.004, DARK)
    for r0, r1 in ((3.55, 3.75), (2.2, 2.3)):
        n = 48
        for i in range(n):
            p, q = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            flat(a, [(r * math.cos(t), 9.5 + r * math.sin(t)) for r, t in ((r0, p), (r1, p), (r1, q), (r0, q))], z + 0.005, DARK)
    for i in range(16):  # the compass rose
        t = math.pi * i / 8
        r, w = (2.1 if i % 4 == 0 else 1.6 if i % 2 == 0 else 1.1), 0.16
        flat(a, [(0.25 * math.cos(t - w), 9.5 + 0.25 * math.sin(t - w)), (r * math.cos(t), 9.5 + r * math.sin(t)), (0.25 * math.cos(t + w), 9.5 + 0.25 * math.sin(t + w))], z + 0.006, DARK if i % 2 == 0 else MAROON)
    year(a, 'MDCCCLXXXVI', 0.75, (0, 3.0, z + 0.006))
    # walls of the hall
    doors = [hole(HALL + 0.0 + x, 2.9, z, z + 5.4, 'door', 1.4, 4) for x in (-5.4, 0, 5.4)] + [
        hole(HALL + x, 1.7, z + 0.9, z + 5.4, 'open', 0.85, 2, (0.33, 0.66)) for x in (-10.3, 10.3)]
    wall(a, (-HALL, 0), (HALL, 0), z, UP, doors, BRICK, CREAM, 0.7)
    for s in (-1, 1):
        x = s * HALL
        p, q = ((x, 0.7), (x, KY0)) if s < 0 else ((x, KY0), (x, 0.7))

        def u(y, s=s):
            return y - 0.7 if s < 0 else KY0 - y
        wall(a, p, q, z, crown, [hole(u(17.0), 3.9, z, z + 4.6, 'gap', 1.7), hole(u(4), 1.2, z, z + 2.4, 'leaf'), hole(u(10), 1.2, z, z + 2.4, 'leaf')], CREAM, CREAM, 0.9, skirt='M_Plaster_Grey')
        for y in (7.0, 12.6):
            bust(a, x, y, z + 2.1, (-s, 0))
        span(a, (x - s * 0.1, x - s * 0.7), (6.2, 7.8), (z + 0.42, z + 0.46), PLY, False)
        solid(a, sorted((x - s * 0.1, x - s * 0.7)), (6.2, 7.8), (z, z + 0.8))
        span(a, (x - s * 0.1, x - s * 0.16), (6.2, 7.8), (z + 0.5, z + 0.9), PLY)
        for y in (6.4, 7.6):
            a.box((0.5, 0.05, 0.42), (x - s * 0.4, y, z + 0.21), BLACK)
        statue(a, s * 4.4, KY1 - 0.75, z)
    for s in (-1, 1):
        for y in (3.2, 7.4, 11.6, 15.8, 19.4):
            x = s * 6.2
            a.box((0.95, 0.95, 0.14), (x, y, z + 0.07), LUSERNA)
            a.lathe([(0.42, 0.14), (0.4, 0.28), (0.34, 0.34), (0.32, 3.3), (0.36, 3.36), (0.36, 3.42)], (x, y, z), LUSERNA, seg=16)
            a.box((1.0, 1.0, 0.24), (x, y, z + 3.56), LUSERNA, bevel=0.06)
            solid(a, (x - 0.34, x + 0.34), (y - 0.34, y + 0.34), (z, spring))
    ys = (-0.1, 3.2, 7.4, 11.6, 15.8, 19.4)
    for x0, x1 in ((-HALL, -6.2), (-6.2, 6.2), (6.2, HALL)):
        for y0, y1 in zip(ys, ys[1:]):
            vault(a, x0, x1, max(y0, 0.0), y1, 1, 1, spring - 0.25, crown - 0.4, CREAM, cross=False)
    for x in (-8, 0, 8):
        for y in (5, 13):
            light(x, y, z + 3.7, 42, 13)
    # corridor: outer wall to the courts, inner wall
    for level, h0 in ((0, z), (1, UP)):
        top = h0 + ORDER
        xs = [x for x in ((-28, -23.5, -19, 15.6, 20.1, 24.6, 29.1, 33.4, 42.6, 47.1, 51.6, 56.1))]
        holes = [hole(NX0 - x, 2.0, h0 + 0.9, h0 + 5.6, 'open', 1.0, 4, (0.25, 0.5, 0.72)) for x in xs]
        if level == 0:
            holes += [hole(NX0 - POLO_DOOR, 3.2, z, z + 3.2, 'gap', 0.9), hole(NX0, 1.5, z, z + 2.6, 'leaf')]
        else:
            holes.append(hole(NX0 - POLO_DOOR, 2.0, h0 + 0.9, h0 + 5.6, 'open', 1.0, 4, (0.25, 0.5, 0.72)))
        wall(a, (NX0, KY1 + 0.6), (k0, KY1 + 0.6), h0, top, holes, BRICK, CREAM, 0.6, skirt='M_Plaster_Grey')
        bays = sorted((NX0 - x, False) for x in xs + [POLO_DOOR])
        dress(a, (NX0, KY1 + 0.6), (13.2, KY1 + 0.6), [b for b in bays if b[0] < NX0 - 13.2], h0, top, rubble=False, brackets=level == 1)
        vault(a, k0, NX0, KY0, KY1, 20, 1, h0 + 4.2, h0 + 6.1, CREAM, cross=True, n=6)
        # inner wall: closed doors; open towards the hall and the stairs
        if level == 0:
            for s in (-1, 1):
                p, q = ((SCALA[0] - 0.3, KY0 - 0.4), (SCALA[1] + 2, KY0 - 0.4))
                p, q = (p, q) if s > 0 else ((-q[0], q[1]), (-p[0], p[1]))
                bar(a, (p[0], KY0 - 0.2), (q[0], KY0 - 0.2), h0, top, 0.4, CREAM, True)
            wall(a, (NX0, KY0), (SCALA[1] + 2, KY0), h0, top, [hole(d, 1.2, h0, h0 + 2.4, 'leaf') for d in (4, 10, 16, 22)], CREAM, None, 0.4, skirt=None)
            for i, x in enumerate((33.4, 42.6, 47.1, 51.6)):
                bust(a, x + 1.6, KY0, h0 + 2.1, (0, 1))
            for x in (16, 20, 24, 28):
                for s in (-1, 1):
                    bust(a, s * x, KY0, h0 + 2.1, (0, 1))
            sign(ch, 'NUOVO POLO DIDATTICO', (POLO_DOOR, KY1 - 0.03, z + 3.55), (0, -1), 0.22)
            text(a, 'DOMUS DEI', 0.24, (0, KY1 - 0.09, z + 2.82), (0, -1, 0), DARK)
        else:
            n1, n0 = SCALA[1], SCALA[0]
            wall(a, (NX0, KY0), (n1 + 2, KY0), h0, top, [hole(d, 1.2, h0, h0 + 2.4, 'leaf') for d in (4, 10, 16, 22)], CREAM, None, 0.4)
            wall(a, (n1, KY0), (-n1, KY0), h0, top, [hole(n1 + d, 1.2, h0, h0 + 2.4, 'leaf') for d in (-6, 6)], CREAM, CREAM, 0.4)
            solid(a, (-n1 - 2, NX0 + T), (KY0 - 0.4, KY1), (h0 - 0.3, h0))
            flat(a, rect(-KEND, NX0 + T, KY0 - 0.4, KY1), h0, MOSAIC)
        bar(a, (k0 + 0.1, SCALA[2] if level == 0 else KY0 - 5), (k0 + 0.1, KY1), h0, top, 0.2, CREAM, True)
        span(a, (k0 + 0.18, k0 + 0.26), (KY0 + 1.1, KY0 + 2.6), (h0, h0 + 2.5), WOOD)
        face(a, [(NX0 - 0.012, KY0, h0 + 3.1), (NX0 - 0.012, KY1, h0 + 3.1), (NX0 - 0.012, KY1, top), (NX0 - 0.012, KY0, top)], (-1, 0, 0), CREAM)
        for x in range(-24, 60, 8):
            light(x, (KY0 + KY1) / 2, h0 + 4.2, 30, 11)
    # the last vault meets the wing's own ceiling
    flat(a, rect(NX0 - 0.02, NX0 + T, KY0, KY1), F0 + 3.1, PLASTER, down=True)
    # great stairs: 22 steps, a landing, 22 steps
    for s in (-1, 1):
        x0, x1, y0, y1 = SCALA
        n, tread = 22, 0.31
        zm = (F0 + UP) / 2
        u1 = x0 + n * tread
        u2 = x1 - n * tread
        flight(a, (s * x0, s * u1), (y0, y1), F0, zm, n, tread, 'x')
        span(a, sorted((s * u1, s * u2)), (y0, y1), (zm - 0.3, zm), LUSERNA, True)
        flight(a, (s * u2, s * x1), (y0, y1), zm, UP, n, tread, 'x')
        span(a, sorted((s * x1, s * (x1 + 2))), (y0, KY0), (UP - 0.3, UP), LUSERNA, True)
        for y in (y0 + 0.08, y1 - 0.08):
            rail(a, [(s * x0, y, F0), (s * u1, y, zm), (s * u2, y, zm), (s * x1, y, UP)], step=0.22, hard=False)
        top = UP + 6.1
        # the outer wall on both storeys, the end wall, the ceiling
        bar(a, (s * (HALL + 0.9), y0 - 0.1), (s * (x1 + 2), y0 - 0.1), F0, top, 0.2, CREAM, True)
        bar(a, (s * (x1 + 2) + s * 0.1, y0 - 0.2), (s * (x1 + 2) + s * 0.1, KY0 - 0.4), F0, top, 0.2, CREAM, True)
        flat(a, rect(*sorted((s * HALL, s * (x1 + 2))), y0 - 0.2, KY0), top, CREAM, down=True)
        bar(a, (s * (HALL + 0.45), y0 - 0.2), (s * (HALL + 0.45), KY0 - 0.4), crown - 0.05, top, 0.9, CREAM, True)
        light(s * 16, 17, F0 + 5.5, 40, 13)
        light(s * 26, 17, UP + 3.5, 40, 13)
    # the steps from the corridor down to the new building
    span(a, (G0 + 0.3, G1 - 0.3), (KY1, 25.0), (F0 - 0.3, F0), LUSERNA, True)
    flight(a, (G0 + 0.3, G1 - 0.3), (25.0 + 7 * 0.3, 25.0), P0, F0, 7, 0.3, 'y')


def year(a, body, size, at):
    """Letters lying on the floor, read by who comes in."""
    b = Asset('tmp', 'Landmarks', 1e9, collision=False)
    letters(b, body, size, (0, 0, 0), (0, -1, 0), DARK)
    for f in b.bm.faces:
        pts = [(v.co.x + at[0], v.co.z + at[1], at[2]) for v in f.verts]
        face(a, pts, (0, 0, 1), DARK)
    b.bm.free()


# ---------------------------------------------------------------- the closed blocks

def front(a, p, q, count, zs, wides=(), arched=True, first=True, brackets=True, t=0.4, skip=()):
    """A closed brick front, dark windows; count: bays; zs: the floors of its orders and the eaves."""
    d = math.dist(p, q)
    bays = [(0.45 + (d - 0.9) * (i + 0.5) / count, i in wides) for i in range(count)]
    for k, (z0, z1) in enumerate(zip(zs, zs[1:])):
        holes = [h for i, (c, w) in enumerate(bays) if (k, i) not in skip for h in order_holes(c, z0, ('dark', 'dark'), w, arched and k == 0)]
        wall(a, p, q, z0, z1, holes, BRICK, None, t, solid=False)
        dress(a, p, q, bays, z0, z1, first and k == 0, brackets=brackets and k == len(zs) - 2)
    if first:
        wall(a, p, q, 0, zs[0], [], LUSERNA, None, t, solid=False)


def outside(a):
    two, three = ORDERS[:3], ORDERS
    # the long front, on both sides of the central pavilion
    for s, end in ((-1, 60.3), (1, 62.4)):
        p, q = ((-end, 0.0), (-13.2, 0.0)) if s < 0 else ((13.2, 0.0), (end, 0.0))
        front(a, p, q, 10, two, (4,) if s < 0 else (5,))
        x0, x1 = sorted((s * 13.2, s * end))
        front(a, *(((-end, 12.6), (-end, 0.0)) if s < 0 else ((end, 0.0), (end, 12.1))), 2, two)
        gable(a, x0, x1, 0, 24, two[-1] + 0.6, 4.6, 'x', 0.9, (s < 0, s > 0))
        dormers(a, x0, x1, 0, 24, two[-1] + 0.6, 4.6, 'x', 5.0, (-1, 1))
        solid(a, (x0, x1), (0, SCALA[2] - 0.4), (0, two[-1]))
        solid(a, sorted((s * (KEND + 0.1), s * (59.4 if s > 0 else end))), (0, KY0 - 0.4), (0, two[-1]))
        solid(a, (x0, x1), (0, 24), (UP + 6.2, two[-1] + 2.5))
    solid(a, (-60.3, -KEND), (0, 24), (0, two[-1]))
    front(a, (-KEND, 24.0), (-60.2, 24.0), 6, two)
    front(a, (-13.2, 24.0), (-KEND, 24.0), 4, two)
    # central pavilion: five bays, three orders, the cream band, the pediment, the raised lantern
    X, tall, deep = 13.2, 23.1, 42.0
    eaves = tall + 1.5
    bays = [(X + x, x == 0) for x in (-10.3, -5.4, 0, 5.4, 10.3)]
    for k in (1, 2):
        z = three[k]
        holes = []
        for c, w in bays:
            holes.append(hole(c, 3.3 if w else 1.9, z + 0.9, z + 6.0, 'dark', 1.65 if w else 0.95, 6 if w else 2, (0.2, 0.4, 0.6)))
        wall(a, (-X, 0), (X, 0), z, three[k + 1], holes, BRICK, None, 0.4, solid=False)
        dress(a, (-X, 0), (X, 0), bays, z, three[k + 1], rubble=False)
    dress(a, (-X, 0), (X, 0), bays, three[0], three[1], True, rubble=False)
    wall(a, (-X, 0), (X, 0), 0, F0, [], LUSERNA, None, 0.4, solid=False)
    for s in (-1, 1):  # brick beside the hall's front
        face(a, [(s * HALL, 0, F0), (s * X, 0, F0), (s * X, 0, UP), (s * HALL, 0, UP)], (0, -1, 0), BRICK)
        p, q = ((X, 0), (X, deep)) if s > 0 else ((-X, deep), (-X, 0))
        n = 9
        front(a, p, q, n, three[2:], (4,), False, False, True)
        # below the third order only the part over the courts is seen
        p, q = ((X, 24), (X, 89)) if s > 0 else ((-X, 89), (-X, 24))
        front(a, p, q, 14, two, (4, 9))
    span(a, (-X - 0.12, X + 0.12), (-0.12, 0.3), (tall - 0.25, eaves), CREAM)
    text(a, 'ISTITUTO DI RIPOSO PER LA VECCHIAIA', 0.98, (0, -0.14, tall + 0.62), (0, -1, 0), DARK)
    for s in (-1, 1):
        bar(a, (s * X, 0.3), (s * X, deep), tall - 0.35, eaves, 0.3, BRICK)
    bar(a, (-X, deep), (X, deep), three[2], eaves, 0.3, BRICK)
    gable(a, -X, X, 0, deep, eaves, 6.0, 'y', 1.0)
    for y, out in ((0, -1), (deep, 1)):
        pane(a, 0, 3.6, eaves + 0.6, eaves + 4.5, y, out, 1.8, 6, (0.2, 0.4))
        for x in (-5, 5):
            n = 16
            ring = [(x + 0.75 * math.cos(2 * math.pi * i / n), y + out * 0.04, eaves + 1.7 + 0.75 * math.sin(2 * math.pi * i / n)) for i in range(n)]
            face(a, ring, (0, out, 0), WHITE)
            face(a, [(x + (v[0] - x) * 0.78, y + out * 0.06, eaves + 1.7 + (v[2] - eaves - 1.7) * 0.78) for v in ring], (0, out, 0), GLASS)
    lx, l0, l1, lb, lt = 9.2, 9.0, 34.0, eaves + 1.4, 34.6
    ring = rect(-lx, lx, l0, l1)
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        n = 5 if i % 2 == 0 else 8
        d = math.dist(p, q)
        zb = lb + 3.2
        wall(a, p, q, lb, lt, [hole(d * (j + 0.5) / n, 1.2, zb + 0.5, lt - 1.1, 'dark', 0, 2, (0.5,)) for j in range(n)], BRICK, None, 0.35, solid=False)
        u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
        o = (u[1], -u[0])
        for j in range(n + 1):
            for e in (-0.4, 0.4):
                s = d * j / n + e
                if 0 < s < d:
                    a.box((0.34, 0.34, lt - zb - 0.5), (p[0] + u[0] * s + o[0] * 0.12, p[1] + u[1] * s + o[1] * 0.12, (zb + lt - 0.5) / 2), BRICK)
        for z0, z1, w in ((zb - 0.3, zb, 0.5), (lt - 0.5, lt - 0.1, 0.6)):
            bar(a, (p[0] + o[0] * 0.1, p[1] + o[1] * 0.1), (q[0] + o[0] * 0.1, q[1] + o[1] * 0.1), z0, z1, w, STONE)
    gable(a, -lx, lx, l0, l1, lt, 3.6, 'y', 0.9)
    solid(a, (-X, X), (24.0, 89), (0, two[-1]))
    solid(a, (-HALL - 0.8, HALL + 0.8), (0, KY0 - 0.4), (UP + 0.01, three[3]))
    solid(a, (-X, X), (0, deep), (UP + 6.2, eaves))
    solid(a, (-lx, lx), (l0, l1), (eaves, lt))
    # rear wing of the central pavilion, with its clock
    front(a, (X, 89), (-X, 89), 5, two, (2,))
    gable(a, -X, X, deep, 89, two[-1] + 0.6, 5.4, 'y', 0.9, (False, True))
    dormers(a, -X, X, deep, 89, two[-1] + 0.6, 5.4, 'y', 4.6)
    span(a, (X + 0.1, X + 0.16), (36.6, 38.6), (three[2] + 3.9, three[2] + 5.9), WHITE)
    face(a, [(X + 0.17, 37.6 + 0.85 * math.cos(2 * math.pi * i / 24), three[2] + 4.9 + 0.85 * math.sin(2 * math.pi * i / 24)) for i in range(24)], (1, 0, 0), 'M_Clock_Face')
    # the wings nobody enters: one to the north, two to the south; the links between them
    pavilion(a, 142.2, 176.8, 13.0, 90.9, (1,), 24.6)
    pavilion(a, -94.3, -60.4, 14.2, 89.4, (1, -1), 24.2)
    pavilion(a, -176.0, -142.2, 12.6, 37.2, (1, -1), 0, 5)
    for y0, y1 in ((50.4, 66.8), (78.1, 94.9)):
        block(a, -176.6, -152.0, y0, y1, three, 5, 3)
    block(a, -152.0, -142.0, 37.2, 94.9, three, 2, 11, axis='y')
    for x0, x1, y0, y1, n in ((95.1, 142.2, 12.4, 39.3, 10), (-142.2, -94.3, 13.6, 37.5, 10)):
        front(a, (x0, y0), (x1, y0), n, two, (n // 2,))
        front(a, (x1, y1), (x0, y1), n, two, (n // 2,))
        gable(a, x0, x1, y0, y1, two[-1] + 0.6, 4.8, 'x', 0.9, (False, False))
        dormers(a, x0, x1, y0, y1, two[-1] + 0.6, 4.8, 'x', 5.0)
        solid(a, (x0, x1), (y0, y1), (0, two[-1] + 2.5))
    # boiler house with its chimney, the small house beside the south court
    for x0, x1, y0, y1, axis in ((-16.8, 15.3, 94.9, 125.8, 'x'), (-74.6, -60.6, 98.3, 115.0, 'y')):
        ring = rect(x0, x1, y0, y1)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            d = math.dist(p, q)
            n = max(2, round(d / 5))
            wall(a, p, q, 0, 5.0, [hole(d * (i + 0.5) / n, 1.8, 1.2, 4.2, 'dark', 0.9, 2, (0.4,)) for i in range(n)], BRICK, None, 0.35, solid=False)
        gable(a, x0, x1, y0, y1, 5.0, 4.2, axis, 0.7)
        solid(a, (x0, x1), (y0, y1), (0, 7))
    x, y = -4.0, 104.0
    a.lathe([(2.6, 4), (2.5, 11), (2.9, 11.2), (2.9, 11.8), (2.1, 12), (1.45, 36), (1.9, 36.3), (1.9, 37.3), (1.5, 37.5), (1.45, 40), (1.65, 40.2), (1.65, 40.6), (1.1, 40.6)], (x, y, 0), BRICK, seg=8, smooth=False)
    solid(a, (x - 2, x + 2), (y - 2, y + 2), (0, 40))
    corso(a)


def block(a, x0, x1, y0, y1, zs, nx, ny, axis='x'):
    ring = rect(x0, x1, y0, y1)
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        n = nx if i % 2 == 0 else ny
        front(a, p, q, n, zs, (n // 2,) if n > 3 else ())
    gable(a, x0, x1, y0, y1, zs[-1] + 0.6, (min(x1 - x0, y1 - y0)) * 0.19, axis, 0.9)
    solid(a, (x0, x1), (y0, y1), (0, zs[-1] + 1))


def pavilion(a, x0, x1, y0, y1, _sides, _near, n=16):
    """A closed wing like the one of the school."""
    m = (x0 + x1) / 2
    ring = rect(x0, x1, y0, y1)
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        k = 7 if i % 2 == 0 else n
        front(a, p, q, k, ORDERS, (3,) if k == 7 else (2, 7, 12) if k == 16 else (2,))
    z = ORDERS[3] + 0.6
    gable(a, x0, x1, y0, y1, z, 6.4, 'y', 1.1)
    dormers(a, x0, x1, y0, y1, z, 6.4, 'y', 4.6)
    for y, out in ((y0, -1), (y1, 1)):
        pane(a, m, 3.4, z + 0.9, z + 4.6, y, out, 1.7, 6, (0.2, 0.4, 0.6))
        for d in (-5.2, 5.2):
            pane(a, m + d, 1.5, z + 0.9, z + 2.9, y, out, 0.75, 2, (0.5,))
    solid(a, (x0, x1), (y0, y1), (0, z + 2))


RAIL_Y = -12.0
GATES = ((0.0, 8.0), (MID, 7.0))


def corso(a):
    """Railing on brick piers along the corso, two gates, the paths to the doors, the steps of the central pavilion."""
    x0, x1 = -142.0, 176.0
    s = x0
    for c, w in [*GATES, (x1 + 2, 4)]:
        e = c - w / 2
        n = max(1, round((e - s) / 6.0))
        for i in range(n + 1):
            x = s + (e - s) * i / n
            big = i in (0, n)
            a.box((0.7 if big else 0.45, 0.7 if big else 0.45, 2.5 if big else 1.9), (x, RAIL_Y, 1.25 if big else 0.95), BRICK)
            a.box((0.86 if big else 0.56, 0.86 if big else 0.56, 0.16), (x, RAIL_Y, 2.58 if big else 1.98), STONE)
        span(a, (s, e), (RAIL_Y - 0.17, RAIL_Y + 0.17), (0, 0.55), BRICK)
        span(a, (s, e), (RAIL_Y - 0.21, RAIL_Y + 0.21), (0.55, 0.63), STONE)
        for z in (0.8, 1.75):
            span(a, (s, e), (RAIL_Y - 0.02, RAIL_Y + 0.02), (z, z + 0.04), BLACK)
        for i in range(int((e - s) / 0.16)):
            a.cyl(0.012, 1.35, (s + 0.16 * (i + 0.5), RAIL_Y, 1.3), BLACK, seg=4, cap=False)
        solid(a, (s, e), (RAIL_Y - 0.2, RAIL_Y + 0.2), (0, 2.0))
        if c < x1:
            for x, k in ((e, 1), (c + w / 2, -1)):  # the leaves, folded in
                for z in (0.15, 1.1, 1.95):
                    span(a, (x + 0.1 * k - 0.02, x + 0.1 * k + 0.02), (RAIL_Y + 0.3, RAIL_Y + w / 2), (z, z + 0.05), BLACK)
                for i in range(int(w / 2 / 0.16) - 1):
                    a.cyl(0.012, 2.0, (x + 0.1 * k, RAIL_Y + 0.35 + 0.16 * i, 1.1), BLACK, seg=4, cap=False)
                solid(a, (x + 0.1 * k - 0.05, x + 0.1 * k + 0.05), (RAIL_Y + 0.3, RAIL_Y + w / 2), (0, 2.1))
        s = c + w / 2
    # paving a little above the generated ground
    n, tread = STEPS_FRONT, 0.34
    flat(a, rect(-7, 7, RAIL_Y + 0.2, -0.05), 0.1, LUSERNA)
    flat(a, rect(MID - 12, MID + 9, RAIL_Y + 0.2, NY0 - 0.05), 0.105, PAVING)
    span(a, (-9.6, 9.6), (-1.8, 0.0), (0, F0), LUSERNA, True)
    flight(a, (-9.6, 9.6), (-1.8 - n * tread, -1.8), 0.0, F0, n, tread, 'y', under=LUSERNA)


# ---------------------------------------------------------------- the new building

def polo(a, ch):
    white = PLASTER
    x0, x1 = PX0 + 0.35, PX1 - 0.35
    # what is dug out: outer walls below the street
    for p, q in (((PX0, 91.5), (PX0, 24.6)), ((PX0, 24.6), (PX1, 24.6)), ((PX1, 24.6), (PX1, 91.5))):
        bar(a, p, q, L2 - 0.3, -0.02, 0.3, white, True)
    for s in (-1, 1):
        for k, (y0, y1) in enumerate(HY):
            big_room(a, ch, k, s, y0, y1)
        for k in (0, 1):
            small_room(a, ch, k, s)
            low_room(a, ch, k, s)
        # corridor walls at the level of the galleries, over the landing and further
        w = G0 if s < 0 else G1
        holes_g, holes_m = [], []

        def u(y, s=s):
            return y - 24.6 if s < 0 else 91.0 - y
        for y in (28.0, 87.0):
            holes_g.append(hole(u(y), 1.6, P0, P0 + 2.3, 'gap'))
        for y in (55.1, 59.9):
            holes_g.append(hole(u(y), 1.2, P0, P0 + 2.3, 'gap'))
        for y in (51.4, 63.6):
            holes_m.append(hole(u(y), 1.7, L1, L1 + 2.3, 'gap'))
        holes_m.append(hole(u(57.5), 1.1, L1, L1 + 2.2, 'leaf'))
        holes_l = [hole(u(y), 1.7, L2, L2 + 2.4, 'gap') for y in (32.0, 57.0, 66.0, 86.0)]
        p, q = ((w, 24.6), (w, 91.0)) if s < 0 else ((w, 91.0), (w, 24.6))
        wall(a, p, q, P0, PROOF, holes_g, white, None, 0.3)
        wall(a, p, q, L1, P0, holes_m, white, None, 0.3)
        wall(a, p, q, L2, L1, holes_l, white, None, 0.3)
        look = (-s, 0)
        wx = sorted((w - s * 0.02, w + s * 0.32))
        for ys, z, half in (((28.0, 87.0), P0, 0.8), ((55.1, 59.9), P0, 0.6), ((51.4, 63.6), L1, 0.85), ((32.0, 57.0, 66.0, 86.0), L2, 0.85)):
            for y in ys:
                sill(a, wx, (y - half, y + half), z)
        for k, y in ((0, 28.0), (1, 87.0)):
            sign(ch, BIG[k, s][0], (w - s * 0.03, y, P0 + 2.6), look)
            bar(ch, (w - s * 0.02, y - 1.1), (w - s * 0.02, y + 1.1), P0 + 2.3, P0 + 2.36, 0.05, BIG[k, s][1])
        for k, y in ((0, 51.4), (1, 63.6)):
            sign(ch, BIG[k, s][0], (w - s * 0.03, y, L1 + 2.6), look)
        for k, y in ((0, 55.1), (1, 59.9)):
            sign(ch, SMALL[k, s][0], (w - s * 0.03, y, P0 + 2.6), look, 0.16)
        for k, y in ((0, 57.0), (1, 66.0)):
            sign(ch, LOW[k, s][0], (w - s * 0.03, y, L2 + 2.7), look)
        # gallery, the wall under its edge, railing, columns, truss, passage below
        g0, g1 = sorted((w, R0 if s < 0 else R1))
        e = R0 if s < 0 else R1
        flat(a, rect(g0, g1, 27.1, 91.6), P0, RESIN)
        flat(a, rect(g0, g1, 27.1, 91.0), P0 - 0.3, white, down=True)
        solid(a, (g0, g1), (27.1, 91.0), (P0 - 0.3, P0))
        bar(a, (e, MEET[0]), (e, MEET[1]), P0 - 0.3, P0, 0.12, white)
        for y0, y1 in ((27.1, MEET[0]), (MEET[1], 91.0)):
            lo = L1
            xx = e + s * 0.1
            bar(a, (xx, y0), (xx, y1), lo, P0, 0.2, white, True)
        for y0, y1, d in ((28.6, MEET[0], 1), (86.4, MEET[1], -1)):  # grey bands and handrail, down along the ramp
            for h, th in ((0.0, 0.28), (0.5, 0.12), (0.8, 0.12)):
                face(a, [(e - s * 0.012, y0, P0 + h), (e - s * 0.012, y1, L1 + h), (e - s * 0.012, y1, L1 + h + th), (e - s * 0.012, y0, P0 + h + th)], (-s, 0, 0), GREY)
            a.tube([(e - s * 0.09, y0, P0 + 0.95), (e - s * 0.09, y1, L1 + 0.95)], 0.03, BLACK, seg=6)
        rail(a, [(e, 28.5, P0), (e, 86.4, P0)], step=0.16)
        for y in (30, 37, 44, 57.5, 71, 78, 85):
            a.cyl(0.19, PROOF - P0, (e + s * 0.32, y, (P0 + PROOF) / 2), 'M_Plaster_Grey', seg=14, cap=False)
            solid(a, (e + s * 0.32 - 0.17, e + s * 0.32 + 0.17), (y - 0.17, y + 0.17), (P0, PROOF))
            if MEET[0] < y < MEET[1]:
                a.cyl(0.19, P0 - 0.3 - L1, (e + s * 0.32, y, (P0 - 0.3 + L1) / 2), 'M_Plaster_Grey', seg=14, cap=False)
                solid(a, (e + s * 0.32 - 0.17, e + s * 0.32 + 0.17), (y - 0.17, y + 0.17), (L1, P0 - 0.3))
        truss(a, e + s * 0.32, 27, 129, PROOF - 0.95, PROOF - 0.12)
        flat(a, rect(g0, g1, 24.6, 129.4), PROOF - 0.02, white, down=True)
        a.tube([(e + s * 1.2, 27.5, PROOF - 0.5), (e + s * 1.2, 104, PROOF - 0.5)], 0.26, 'M_Paint_Silver', seg=12)
        # the way under the gallery to the cistern
        side = [(G0 + 0.0, MEET[1]), (R0 - 0.2, MEET[1]), (R0 - 0.2, 90.75), (35.55, 91.09), (34.1, 91.92), (G0, 91.6)]
        ring = side if s < 0 else [(2 * PM - x, y) for x, y in side]
        flat(a, ring, L1, RESIN)
        upright(a, ring, L1 - 0.3, L1)
        flat(a, ring, L1 - 0.3, white, down=True)
        for i in ((2,), (4,)):
            p, q = ring[i[0]], ring[i[0] + 1]
            bar(a, p, q, L1, P0 - 0.3, 0.08, white, True)
        for y in (70, 80):
            lamp(a, (g0 + g1) / 2, y, P0 - 0.3, 0.3, 1.2)
        light((g0 + g1) / 2, 76, -0.9, 16, 10)
        sign(ch, 'AULA MAGNA', (e + s * 1.35, MEET[1] + 0.05, L1 + 2.75), (0, -1), 0.2)
    # first steps end here; ramps, the floor between them
    flat(a, rect(R0, R1, 27.1, 28.6), P0, RESIN)
    solid(a, (R0, R1), (27.05, 28.65), (P0 - 0.3, P0))
    for y0, y1, look in ((28.6, MEET[0], 1), (86.4, MEET[1], -1)):
        quad = [(R0, y0, P0), (R1, y0, P0), (R1, y1, L1), (R0, y1, L1)]
        face(a, quad, (0, 0, 1), RESIN)
        face(a, [(x, y, z - 0.3) for x, y, z in quad], (0, 0, -1), white)
        a.collide_hull([(x, y + (0 if z > L1 else 0.05 * look), z - d) for x, y, z in quad for d in (0, 0.3)])
        for i in range(1, 27):
            t = i / 27
            y, z = y0 + (y1 - y0) * t, P0 + (L1 - P0) * t
            span(a, (R0 + 0.35, R1 - 0.35), (y - 0.03, y + 0.03), (z - 0.02, z + 0.006), DARK)
    flat(a, rect(R0, R1, 86.4, 91.6), P0, RESIN)
    flat(a, rect(R0, R1, 86.4, 91.0), P0 - 0.3, white, down=True)
    solid(a, (R0, R1), (86.35, 91.0), (P0 - 0.3, P0))
    wx0, wx1, wy0, wy1 = WELL
    floor(a, rect(G0, G1, *MEET), [rect(*WELL)], L1, RESIN, 0.35)
    solid(a, (G0, wx0), MEET, (L1 - 0.35, L1))
    solid(a, (wx1, G1), MEET, (L1 - 0.35, L1))
    solid(a, (wx0, wx1), (MEET[0], wy0), (L1 - 0.35, L1))
    solid(a, (wx0, wx1), (wy1, MEET[1]), (L1 - 0.35, L1))
    n = 25
    flight(a, (wx0 + 0.05, wx1 - 0.05), (wy0 + n * 0.3, wy0), L2, L1, n, 0.3, 'y')
    for x in (wx0 - 0.03, wx1 + 0.03):
        rail(a, [(x, wy0, L1), (x, wy1, L1)])
        a.tube([(x + (0.1 if x < PM else -0.1), wy0, L1 + 0.95), (x + (0.1 if x < PM else -0.1), wy1, L2 + 0.95)], 0.025, BLACK, seg=6)
    rail(a, [(wx0, wy1 + 0.03, L1), (wx1, wy1 + 0.03, L1)])
    sign(ch, 'AULA ROSA - AULA AZZURRA - CAFFETTERIA', (PM, wy0 - 0.02, L1 + 2.55), (0, -1), 0.13)
    for x in (wx0, wx1):
        a.box((0.05, 0.05, 2.7), (x - 0.03 if x < PM else x + 0.03, wy0 - 0.02, L1 + 1.35), GREY)
    # lowest corridor
    lo0, lo1 = 30.0, 91.0
    flat(a, rect(PX0, PX1, 24.6, lo1), L2, RESIN)
    solid(a, (PX0, PX1), (24.6, lo1), (L2 - 0.3, L2))
    for y in (lo0, lo1):
        holes = [hole(PM - G0, 1.6, L2, L2 + 2.4, 'gap')] if y == lo1 else []
        wall(a, (G0, y), (G1, y), L2, L1 - 0.3, holes, white, white, 0.2) if y == lo1 else bar(a, (G0, y), (G1, y), L2, L1 - 0.3, 0.2, white, True)
    flat(a, rect(G0, G1, lo0, MEET[0]), L1 - 0.3, white, down=True)
    flat(a, rect(G0, G1, MEET[1], lo1), L1 - 0.31, white, down=True)
    solid(a, (G0, G1), (24.7, MEET[0]), (L1 - 0.3, L1 - 0.02))
    solid(a, (R0 - 0.3, R1 + 0.3), (MEET[1], 91.0), (L1 - 0.3, L1 - 0.02))
    for y in (34, 42, 70, 78, 86):
        lamp(a, PM, y, L1 - 0.32, 0.3, 2)
    for y in (36, 48, 62, 74, 86):
        light(PM, y, L1 - 1.0, 24, 11)
    for y in range(32, 130, 8):
        a.lathe([(0.3, 0.0), (0.24, 0.16), (0.08, 0.32), (0.03, 0.36)], (PM, y, 4.6), 'M_Paint_Silver', seg=12)
        flat(a, [(PM + 0.26 * math.cos(math.pi * i / 6), y + 0.26 * math.sin(math.pi * i / 6)) for i in range(12)], 4.62, LIGHT, down=True)
        a.tube([(PM, y, 4.95), (PM, y, 6.9)], 0.01, BLACK, seg=4)
        light(PM, y, 4.2, 40, 12)
    cistern(a, ch)
    tail(a, ch)
    roofs(a)


def truss(a, x, y0, y1, z0, z1):
    """White tubular girder."""
    for z in (z0, z1):
        a.tube([(x, y0, z), (x, y1, z)], 0.07, WHITE, seg=6)
    n = round((y1 - y0) / 1.5)
    for i in range(n):
        y, d = y0 + (y1 - y0) * i / n, (y1 - y0) / n
        a.tube([(x, y, z0), (x, y + d / 2, z1), (x, y + d, z0)], 0.035, WHITE, seg=5)


def big_room(a, ch, k, s, y0, y1):
    """One of the four rooms of 424 seats: 20 tiers from the gallery down to the floor between the ramps."""
    name, colour = BIG[k, s]
    x0, x1 = (PX0 + 0.35, G0 - 0.3) if s < 0 else (G1 + 0.3, PX1 - 0.35)
    r = Room(x0, x1, y0, y1, (0, 1) if k == 0 else (0, -1))
    n, dv = 20, 0.9
    back = r.depth - 2.9
    v0 = back - n * dv
    rise = (P0 - L1) / n
    w = r.width / 2
    flat(a, [r.p(-w, back), r.p(w, back), r.p(w, r.depth), r.p(-w, r.depth)], P0, RESIN)
    ys = sorted((r.p(0, back)[1], r.p(0, r.depth)[1]))
    solid(a, (x0, x1), ys, (P0 - 0.4, P0))
    flat(a, [r.p(-w, 0), r.p(w, 0), r.p(w, v0), r.p(-w, v0)], L1, RESIN)
    ys = sorted((r.p(0, 0)[1], r.p(0, v0)[1]))
    solid(a, (x0, x1), ys, (L1 - 0.35, L1))
    steps(a, r, v0, dv, n, L1, rise)
    seats(ch, a, r, L1 + rise, 424, 0.55, dv, v0 + 0.55, 2, 1.1, 1.65, rise=rise, desk=0.27)
    # walls: the two short ones, the outer one; the corridor's is already there
    for y, out in ((y0, 1), (y1, -1)):
        lo = L1 if (y == y1) == (k == 0) else P0 - 0.4
        bar(a, (x0, y - out * 0.1), (x1, y - out * 0.1), lo, PROOF, 0.2, PLASTER, True)
    xo = x0 if s < 0 else x1
    bar(a, (xo + s * 0.1, y0), (xo + s * 0.1, y1), L1, PROOF, 0.2, PLASTER, True)
    inner = x1 if s < 0 else x0  # inner face of the corridor's wall
    for z0, z1, doors in ((L1, P0, [51.4 if k == 0 else 63.6]), (P0, PROOF, [28.0 if k == 0 else 87.0])):
        p, q = ((inner, y1), (inner, y0)) if s < 0 else ((inner, y0), (inner, y1))
        d = [(y1 - y if s < 0 else y - y0) for y in doors]
        wall(a, p, q, z0, z1, [hole(e, 1.7 if z0 == L1 else 1.6, z0, z0 + 2.3, 'gap') for e in d], PLASTER, None, 0.02, solid=False)
    # the board, twice as large; the band of colour, the triangles, the wooden panel on the ceiling, ducts
    teacher(a, r, L1, high=2.5)
    r.bar(a, (-2.6, 2.6), (0.02, 0.07), (L1 + 2.35, L1 + 3.7), DARK)
    for z, h, m in ((1.0, 0.35, colour), (1.5, 0.1, GREY), (0.75, 0.1, GREY)):
        for u0, u1 in ((-w + 0.01, -2.9), (2.9, w - 0.01)):
            r.bar(a, (u0, u1), (0.0, 0.015), (L1 + z, L1 + z + h), m)
    for u in (-1, 1):
        c = u * (w - 2.1)
        face(a, [(*r.p(c - 0.6, 0.02), L1 + 4.6), (*r.p(c + 0.6, 0.02), L1 + 4.6), (*r.p(c, 0.02), L1 + 3.3)], (r.back[0], r.back[1], 0), colour)
    flat(a, rect(x0, x1, y0, y1), PROOF - 0.3, PLASTER, down=True)
    r.bar(a, (-4.5, 4.5), (1.0, 9.0), (PROOF - 0.62, PROOF - 0.54), PLY)
    for u in (-w + 1.0, w - 1.0):
        a.tube([(*r.p(u, 1.0), PROOF - 0.75), (*r.p(u, r.depth - 0.6), PROOF - 0.75)], 0.32, 'M_Paint_Silver', seg=12)
    for v in (4, 11, 17, 23.5):
        for u in (-3.4, 3.4):
            x, y = r.p(u, v)
            lamp(a, x, y, PROOF - (0.62 if v < 9 else 0.3), 0.9, 0.9)
        x, y = r.p(0, v)
        light(x, y, PROOF - 1.1, 60, 14)
    e = inner + s * 0.75
    top, low = (28.0, 51.4) if k == 0 else (87.0, 63.6)
    STOPS[name] = ('polo', [(R0 - 0.9 if s < 0 else R1 + 0.9, top), (inner + s * 0.6, top), (inner + s * 0.55, low)])
    STOPS[name + ', lower door'] = ('meet', [(35.0 if s < 0 else 41.0, low), (inner + s * 0.6, low), (e + s * 2, low)])


def small_room(a, ch, k, s):
    """Four small rooms on the galleries, between the large ones."""
    name, count = SMALL[k, s]
    x0, x1 = (PX0 + 0.35, G0 - 0.3) if s < 0 else (G1 + 0.3, PX1 - 0.35)
    y0, y1 = (53.2, 57.4) if k == 0 else (57.6, 61.8)
    flat(a, rect(x0, x1, y0, y1), P0, RESIN)
    if k == 0:
        solid(a, (x0, x1), (53.0, 62.0), (P0 - 0.3, P0))
        bar(a, (x0, 57.5), (x1, 57.5), P0, PROOF, 0.2, PLASTER, True)
        xo = x0 if s < 0 else x1
        bar(a, (xo + s * 0.1, 53), (xo + s * 0.1, 62), P0, PROOF, 0.2, PLASTER, True)
    for y, look in ((y0 + 0.005, 1), (y1 - 0.005, -1)):
        face(a, [(x0, y, P0), (x1, y, P0), (x1, y, PROOF), (x0, y, PROOF)], (0, look, 0), PLASTER)
    inner = x1 if s < 0 else x0
    door = 55.1 if k == 0 else 59.9
    p, q = ((inner, y1), (inner, y0)) if s < 0 else ((inner, y0), (inner, y1))
    wall(a, p, q, P0, PROOF, [hole(y1 - door if s < 0 else door - y0, 1.2, P0, P0 + 2.3, 'gap')], PLASTER, None, 0.02, solid=False)
    flat(a, rect(x0, x1, y0, y1), 3.2, PLASTER, down=True)
    r = Room(x0, x1, y0, y1, (s, 0))
    teacher(a, r, P0)
    seats(ch, a, r, P0, count, 0.62, 1.15, 3.6, 1, 1.0)
    for d in (-4, 0, 4):
        lamp(a, (x0 + x1) / 2 + d, (y0 + y1) / 2, 3.2, 1.2, 0.3)
    light((x0 + x1) / 2, (y0 + y1) / 2, 2.6, 34, 11)
    key = name if name != 'SALA STUDIO' else 'SALA STUDIO, galleria'
    STOPS[key] = ('polo', [(R0 - 0.9 if s < 0 else R1 + 0.9, door), (inner + s * 0.6, door), (inner + s * 2.4, door)])


def low_room(a, ch, k, s):
    """The lowest floor: Rosa, Azzurra, cafeteria, study room."""
    name, count = LOW[k, s]
    x0, x1 = (PX0 + 0.35, G0 - 0.3) if s < 0 else (G1 + 0.3, PX1 - 0.35)
    y0, y1 = (30.0, 60.0) if k == 0 else (64.0, 88.0)
    top = L1 - 0.36
    for y in (y0 - 0.1, y1 + 0.1):
        bar(a, (x0 - 0.3, y), (x1 + 0.3, y), L2, top, 0.2, PLASTER, True)
    flat(a, rect(x0, x1, y0, y1), top, PLASTER, down=True)
    solid(a, (x0, x1), (y0, y1), (top, top + 0.02))
    inner = x1 if s < 0 else x0
    doors = (32.0, 57.0) if k == 0 else (66.0, 86.0)
    p, q = ((inner, y1), (inner, y0)) if s < 0 else ((inner, y0), (inner, y1))
    wall(a, p, q, L2, top, [hole(y1 - d if s < 0 else d - y0, 1.7, L2, L2 + 2.4, 'gap') for d in doors], PLASTER, None, 0.02, solid=False)
    for i in range(3):
        y = y0 + (y1 - y0) * (i + 0.5) / 3
        for d in (-3.5, 3.5):
            lamp(a, (x0 + x1) / 2 + d, y, top, 1.2, 1.2)
        light((x0 + x1) / 2, y, top - 0.6, 46, 13)
    cx = (x0 + x1) / 2
    if count:
        r = Room(x0, x1, y0, y1, (0, 1))
        colour = 'M_Paint_Maroon' if name == 'AULA ROSA' else 'M_Paint_Sky'
        teacher(a, r, L2, colour, top - L2)
        seats(ch, a, r, L2, count, 0.58, 1.3, 4.2, 2, 1.2, 1.5)
        door = 66.0
        STOPS[name] = ('low', [(PM - 2.5 if s < 0 else PM + 2.5, door), (inner + s * 0.65, door), (inner + s * 0.6, 86.0)])
    else:
        for i in range(3):
            for j in range(6):
                table(a, ch, (cx - 4.4 + 4.4 * i, y0 + 4.6 + 4.2 * j), L2, 1.8, 0.9, 4)
        if name == 'CAFFETTERIA':
            span(a, (x0 + 1, x1 - 5), (y0 + 1.5, y0 + 2.1), (L2, L2 + 1.05), PLY, True)
            span(a, (x0 + 0.9, x1 - 4.9), (y0 + 1.4, y0 + 2.2), (L2 + 1.05, L2 + 1.1), BLACK)
            for i in range(3):
                span(a, (x0 + 1.5 + 3 * i, x0 + 2.7 + 3 * i), (y0 + 0.05, y0 + 0.75), (L2, L2 + 1.9), (RED, BLUE, 'M_Paint_Silver')[i], True)
        key = name if name == 'CAFFETTERIA' else 'SALA STUDIO, piano -2'
        STOPS[key] = ('low', [(PM - 2.5 if s < 0 else PM + 2.5, 57.0), (inner + s * 0.8, 57.0), (inner + s * 0.8, 40.0)])


def cistern(a, ch):
    """The old round cistern: a thick pillar, a brick vault, a ring floor and stairs round the pillar."""
    cx, cy = CIST
    n, top = 24, P0 - 0.3

    def pt(r, i):
        t = math.radians(-90 + 15 * i)
        return cx + r * math.cos(t), cy + r * math.sin(t)
    # segment i spans i-0.5 .. i+0.5; 0 looks at the front building
    ways1, ways2 = (2, -2 % n, 12), (0,)
    rim = CR + 0.35
    for i in range(n):
        p, q, m = pt(CR, i - 0.5), pt(CR, i + 0.5), pt(1, i)
        look = (cx - m[0], cy - m[1], 0)
        for z0, z1, ways, high in ((L2, L1, ways2, 2.4), (L1, top, ways1, 2.25)):
            lo = z0 + high if i in ways else z0
            face(a, [(*p, lo), (*q, lo), (*q, z1), (*p, z1)], look, BRICK)
            upright(a, [p, q, pt(CR + 0.3, i + 0.5), pt(CR + 0.3, i - 0.5)], lo, z1)
            if i in ways:
                p2, q2 = pt(rim, i - 0.5), pt(rim, i + 0.5)
                face(a, [(*p, lo), (*q, lo), (*q2, lo), (*p2, lo)], (0, 0, -1), BRICK)
                for v, w in ((p, p2), (q, q2)):
                    face(a, [(*v, z0), (*w, z0), (*w, lo), (*v, lo)], (m[0] - v[0], 0, 0) if abs(m[0] - v[0]) > 0.02 else (cx - v[0], cy - v[1], 0), BRICK)
                flat(a, [p, q, q2, p2], z0 + 0.003, LUSERNA)
        # bottom floor and ring
        sector = [pt(1.2, i - 0.5), pt(1.2, i + 0.5), pt(rim, i + 0.5), pt(rim, i - 0.5)]
        flat(a, sector, L2, 'M_Porphyry_Cobbles')
        ring = [pt(3.9, i - 0.5), pt(3.9, i + 0.5), pt(rim, i + 0.5), pt(rim, i - 0.5)]
        flat(a, ring, L1, 'M_Porphyry_Cobbles')
        flat(a, ring, L1 - 0.25, PLASTER, down=True)
        upright(a, ring, L1 - 0.25, L1)
        p, q = pt(3.9, i - 0.5), pt(3.9, i + 0.5)
        face(a, [(*p, L1 - 0.25), (*q, L1 - 0.25), (*q, L1), (*p, L1)], look, GREY)
    # floor of the bottom as one shape; its outside wall is the ground
    upright(a, [pt(rim, i) for i in range(0, n, 2)], L2 - 0.3, L2)
    a.lathe([(1.3, L2), (1.3, L1 + 0.2), (1.45, L1 + 1.0), (2.0, L1 + 2.0), (3.3, -0.62), (4.6, -0.75), (CR, -1.1)], (cx, cy, 0), BRICK, seg=n)
    upright(a, [pt(1.3, i) for i in range(0, n, 3)], L2, -0.6)
    for i in range(0, n, 6):
        x, y = pt(5.0, i + 3)
        a.cyl(0.11, L1 - 0.25 - L2, (x, y, (L1 - 0.25 + L2) / 2), GREY, seg=10, cap=False)
    # stairs: 25 steps of 9 degrees, from the ring down to the bottom; they start beside the middle of the back
    m, a0, da = 25, 100.0, 9.0
    rise = (L1 - L2) / m
    ri, ro = 1.9, 3.82

    def pol(r, t):
        return cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))
    for i in range(m - 1):
        t0, t1, z = a0 + da * i, a0 + da * (i + 1), L1 - rise * (i + 1)
        ring = [pol(ri, t0), pol(ro, t0), pol(ro, t1), pol(ri, t1)]
        flat(a, ring, z, LUSERNA)
        flat(a, ring, z - 0.22, GREY, down=True)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            c = pol((ri + ro) / 2, t0 + da / 2)
            face(a, [(*p, z - 0.22), (*q, z - 0.22), (*q, z), (*p, z)], ((p[0] + q[0]) / 2 - c[0], (p[1] + q[1]) / 2 - c[1], 0), GREY)
        upright(a, [pol(ri, t0), pol(ro, t0), pol(ro, t1 + 0.6), pol(ri, t1 + 0.6)], z - 0.22, z)
    for r in (ri + 0.04, ro - 0.04):
        rail(a, [(*pol(r, a0 + da * i), L1 - rise * i) for i in range(m)], step=0.3)
    # railing of the ring, open where the stairs begin
    gap = 32.0
    rail(a, [(*pol(3.95, a0 + 2 + (360 - gap) * i / 24), L1) for i in range(25)], step=0.16)
    x, y = pol(3.95, a0 + 2)
    # the stairs start at a0 and go on with growing angles: one steps onto them from the free stretch before a0
    ring = [pol(1.9, a0 - 30), pol(3.95, a0 - 30), pol(3.95, a0 - 15), pol(3.95, a0), pol(1.9, a0)]
    flat(a, ring, L1 + 0.002, LUSERNA)
    flat(a, ring, L1 - 0.25, PLASTER, down=True)
    upright(a, ring[:3] + [pol(3.95, a0 + 0.6), pol(1.9, a0 + 0.6)], L1 - 0.25, L1)
    rail(a, [(*pol(1.94, a0 - 30), L1), (*pol(1.94, a0), L1)], step=0.2)
    rail(a, [(*pol(3.9, a0 - 30), L1), (*pol(1.94, a0 - 30), L1)], step=0.2)
    for t in (45, 135, 225, 315):
        x, y = pol(5.4, t)
        a.box((0.16, 0.16, 0.1), (x, y, -0.95), LIGHT)
        light(*pol(4.6, t), -1.35, 13, 7)
    for t in (0, 180):
        light(*pol(4.4, t), L1 - 0.8, 12, 8)
    # seen from the hall above: the dome's back in its pit, with a glazed eye
    a.lathe([(4.4, -0.35), (3.4, -0.2), (2.2, -0.08), (1.2, -0.02)], (cx, cy, 0), 'M_Porphyry_Cobbles', seg=n, smooth=True)
    a.lathe([(1.2, -0.02), (1.2, 0.18), (1.1, 0.2)], (cx, cy, 0), LUSERNA, seg=n)
    a.lathe([(1.1, 0.19), (0.0, 0.3)], (cx, cy, 0), 'M_Polycarbonate', seg=n)
    a.lathe([(4.4, -0.35), (4.4, P0)][::-1], (cx, cy, 0), LUSERNA, seg=n)
    solid(a, (cx - 3.1, cx + 3.1), (cy - 3.1, cy + 3.1), (-0.45, -0.12))


def tail(a, ch):
    """Entrance hall on the street behind, over the Aula Magna."""
    cx, cy = CIST
    n = 24
    eye = [(cx + 4.4 * math.cos(2 * math.pi * i / n), cy + 4.4 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    ring = [(22.8, 91.6), *TAIL[1:-1], (59.2, 91.6)]
    patch(a, ring, [eye], lambda x, y: (x, y, P0), (0, 0, 1), RESIN)
    patch(a, ring, [eye], lambda x, y: (x, y, P0 - 0.3), (0, 0, -1), PLASTER)
    for x0, x1 in ((22.8, G0), (G1, 59.2)):  # up to the wall of the north wing, over the rooms of the basement
        flat(a, rect(x0, x1, 89.0, 91.6), P0, RESIN)
        flat(a, rect(x0, x1, 89.0, 91.6), P0 - 0.3, PLASTER, down=True)
        solid(a, (x0, x1), (89.0, 91.0), (P0 - 0.3, P0))
    r2 = [(cx + 4.45 * math.cos(2 * math.pi * i / n), cy + 4.45 * math.sin(2 * math.pi * i / n), P0) for i in range(n + 1)]
    rail(a, r2, step=0.16)
    # collision of the floor: round the pit, then to the back door
    q = 4.4
    solid(a, (22.8, cx - q), (91.0, 105.6), (P0 - 0.3, P0))
    solid(a, (cx + q, 59.2), (91.0, 105.6), (P0 - 0.3, P0))
    solid(a, (cx - q, cx + q), (91.0, cy - q), (P0 - 0.3, P0))
    solid(a, (cx - q, cx + q), (cy + q, 105.6), (P0 - 0.3, P0))
    solid(a, (31.6, 62.4), (105.6, 129.6), (P0 - 0.3, P0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (cx + sx * q, cy + sy * q)
            upright(a, [c, (c[0] - sx * 2.55, c[1]), (c[0], c[1] - sy * 2.55)], P0 - 0.3, P0)
    # outer walls of the hall
    pts = TAIL
    for i, (p, r) in enumerate(zip(pts, pts[1:])):
        back = i == 3
        if back:
            continue
        wall(a, r, p, 0, PROOF, [], PLASTER, PLASTER, 0.3, low=P0)
    # the glazed front on the yard: posts, transoms, three open doors
    y, x0, x1 = 129.6, 31.6, 62.4
    doors = [(36.8, 1.8), (39.2, 1.8), (47.0, 1.8)]
    s = x0
    for c, w in [*doors, (x1 + 1, 2)]:
        e = min(x1, c - w / 2)
        solid(a, (s, e), (y - 0.1, y + 0.1), (0, PROOF))
        s = c + w / 2
        if s < x1:
            solid(a, (c - w / 2, c + w / 2), (y - 0.1, y + 0.1), (2.55, PROOF))
            for x, k in ((c - w / 2, 1), (c + w / 2, -1)):
                for d in (0.0, 0.8):
                    a.box((0.05, 0.05, 2.35), (x + 0.03 * k, y + 0.05 + d, 1.35), GREY)
                for z in (0.25, 1.2, 2.5):
                    span(a, (x + 0.03 * k - 0.025, x + 0.03 * k + 0.025), (y + 0.05, y + 0.85), (z - 0.04, z + 0.04), GREY)
    posts = sorted({x0, x1, *[c + d * w / 2 for c, w in doors for d in (-1, 1)], 33.4, 35.0, 42.4, 44.4, 50.0, 52.4, 54.9, 57.4, 59.9})
    for x in posts:
        a.box((0.1, 0.14, PROOF), (x, y, PROOF / 2), GREY)
    for z in (2.55, PROOF - 0.1):
        span(a, (x0, x1), (y - 0.05, y + 0.05), (z - 0.05, z + 0.05), GREY)
    span(a, (x0, x1), (y - 0.1, y + 0.1), (0, P0), LUSERNA)
    flat(a, rect(PM - 9, x1 + 1, y + 0.1, y + 4.0), 0.12, LUSERNA)
    solid(a, (PM - 9, x1 + 1), (y + 0.1, y + 4.0), (0, 0.12))
    # benches, stall of the students, model of the palace in its case
    for i in range(3):
        for j in range(4):
            r = Room(57.4 - 0.3 - 1.4, 57.4 - 0.3, 100 + i * 3.5 + j * 0.6, 100.6 + i * 3.5 + j * 0.6, (-1, 0))
            from sme_parts import chair
            chair(ch, r, 0, 1.0, P0)
        solid(a, (56.5, 57.1), (100 + i * 3.5, 102.4 + i * 3.5), (P0, P0 + 0.8))
    span(a, (PM - 0.9, PM + 0.9), (109.6, 110.4), (P0 + 0.7, P0 + 0.8), MAROON)
    for x in (-0.8, 0.8):
        a.box((0.06, 0.6, 0.7), (PM + x, 110, P0 + 0.35), BLACK)
    for x, y0, w, d, h in ((-0.6, 110, 0.4, 0.3, 0.12), (0, 110, 0.35, 0.35, 0.2), (0.6, 110, 0.4, 0.3, 0.12), (0, 110.2, 1.5, 0.1, 0.08)):
        a.box((w, d, h), (PM + x * 0.9, y0, P0 + 0.8 + h / 2), BRICK)
    solid(a, (PM - 0.9, PM + 0.9), (109.6, 110.4), (P0, P0 + 1.1))
    for x in (33.6, 42.4):
        for yy in (106.5, 113.5, 120.5, 127.0):
            a.cyl(0.28, PROOF - P0, (x, yy, (P0 + PROOF) / 2), 'M_Plaster_Grey', seg=16, cap=False)
            solid(a, (x - 0.25, x + 0.25), (yy - 0.25, yy + 0.25), (P0, PROOF))
    for x, yy in ((27, 97), (52, 97), (52, 108), (52, 116), (52, 124)):
        lamp(a, x, yy, PROOF - 0.05, 1.2, 1.2)
        light(x, yy, 3.5, 38, 13)
    # below: foyer and Aula Magna
    mx0, mx1, my0, my1 = MAGNA
    foy = 103.75
    low, top = L1, P0 - 0.31
    flat(a, rect(34.0, 60.0, foy, my1), low, RESIN)
    solid(a, (33.6, 60.4), (103.0, my1 + 0.4), (low - 0.3, low))
    wall(a, (34.0, foy), (60.0, foy), low, top, [hole(PM - 34.0, 1.75, low, low + 2.25, 'gap')], PLASTER, PLASTER, 0.02, solid=False)
    solid(a, (34.0, PM - 0.87), (foy - 0.3, foy), (low, top))
    solid(a, (PM + 0.87, 60.0), (foy - 0.3, foy), (low, top))
    for x in (33.9, 60.1):
        bar(a, (x, foy - 0.2), (x, my1), low, top, 0.2, PLASTER, True)
    bar(a, (mx0, my1 + 0.1), (mx1, my1 + 0.1), low, top, 0.2, PLASTER, True)
    doors = (36.0, 47.0, 58.0)
    wall(a, (mx0, my0 - 0.3), (mx1, my0 - 0.3), low, top, [hole(x - mx0, 1.8, low, low + 2.4, 'gap') for x in doors], PLASTER, PLASTER, 0.3)
    for x in doors:
        sign(ch, 'AULA MAGNA', (x, my0 - 0.33, low + 2.7), (0, -1), 0.18)
    flat(a, rect(34.0, 60.0, foy, my1), top, PLASTER, down=True)
    r = Room(*MAGNA, (0, 1))
    teacher(a, r, low, MAROON, top - low)
    seats(ch, a, r, low, 272, 0.6, 1.15, 4.2, 3, 1.3, 1.5)
    r.bar(a, (-12.9, 12.9), (0.0, 0.03), (low + 0.02, low + 0.3), PLY)
    for x in (39, 47, 55):
        for yy in (110.5, 116, 121.5, 126.5):
            lamp(a, x, yy, top, 1.2, 1.2)
        for yy in (112, 122):
            light(x, yy, top - 0.5, 34, 11)
        lamp(a, x, 105.4, top, 1.6, 0.3)
        light(x, 105.5, top - 0.5, 16, 8)
    STOPS['AULA MAGNA'] = ('magna', [(PM, 105.4), (36.0, 105.4), (36.0, 108.6), (34.7, 109.2), (34.7, 126.5)])


def roofs(a):
    """The green roof with its white edge, the glazed ridge over the corridor on blue ribs, the pyramid, the back canopy."""
    left = [(PX0, 24.2), (G0, 24.2), (G0, 129.6), (31.6, 129.6), (31.6, 105.6), (22.8, 105.6), (22.8, 89.0), (PX0, 89.0)]
    right = [(G1, 24.2), (PX1, 24.2), (PX1, 92.6), (57.4, 97.0), (57.4, 117.4), (62.4, 121.2), (62.4, 129.6), (G1, 129.6)]
    pyramid = rect(45.5, 53.5, 94.0, 102.0)
    for ring, holes in ((left, []), (right, [pyramid])):
        patch(a, ring, holes, lambda x, y: (x, y, PROOF + 0.12), (0, 0, 1), GRASS)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            bar(a, p, q, PROOF - 0.35, PROOF + 0.35, 0.24, 'M_Concrete_Stadium')
    patch(a, right, [pyramid], lambda x, y: (x, y, PROOF - 0.03), (0, 0, -1), PLASTER)
    patch(a, left, [], lambda x, y: (x, y, PROOF - 0.03), (0, 0, -1), PLASTER)
    solid(a, (PX0, G0), (24.2, 89), (PROOF - 0.2, PROOF + 0.1))
    solid(a, (G1, PX1), (24.2, 92), (PROOF - 0.2, PROOF + 0.1))
    solid(a, (31.6, G0), (89, 129.6), (PROOF - 0.2, PROOF + 0.1))
    solid(a, (22.8, 31.6), (89, 105.6), (PROOF - 0.2, PROOF + 0.1))
    solid(a, (G1, 57.4), (92, 129.6), (PROOF - 0.2, PROOF + 0.1))
    # outer walls above the street
    for p, q in (((PX0, 89.0), (PX0, 24.4)), ((PX1, 24.4), (PX1, 92.6)), ((22.8, 89.0), (PX0, 89.0)), ((PX0, 24.4), (G0, 24.4)), ((G1, 24.4), (PX1, 24.4))):
        wall(a, p, q, 0, PROOF, [], 'M_Concrete_Stadium', None, 0.1)
    # ridge
    e, h, y0, y1 = PROOF + 0.35, 2.5, 24.1, 134.0

    def panels(c, half, z, rise, ya, yb, step=2.0):
        m = round((yb - ya) / step)
        for s in (-1, 1):
            p, q = (c + s * half, z), (c, z + rise)
            face(a, [(p[0], ya, p[1] + 0.12), (p[0], yb, p[1] + 0.12), (q[0], yb, q[1] + 0.12), (q[0], ya, q[1] + 0.12)], (s * 0.5, 0, 1), 'M_Polycarbonate')
            for i in range(m + 1):
                y = ya + (yb - ya) * i / m
                a.tube([(p[0], y, p[1]), (q[0], y, q[1])], 0.09 if i % 2 == 0 else 0.04, BLUE if i % 2 == 0 else WHITE, seg=4)
            for t in (0.02, 0.35, 0.68):
                a.tube([(p[0] + (q[0] - p[0]) * t, ya, p[1] + (q[1] - p[1]) * t + 0.06), (p[0] + (q[0] - p[0]) * t, yb, p[1] + (q[1] - p[1]) * t + 0.06)], 0.035, WHITE, seg=4)
        a.tube([(c, ya, z + rise + 0.1), (c, yb, z + rise + 0.1)], 0.12, 'M_Paint_Silver', seg=6)
    panels(PM, (G1 - G0) / 2, e, h, y0, y1)
    for y in (24.4, 129.6):
        for i in range(-4, 5):
            x = PM + i
            z = e + h * (1 - abs(i) / 4.5)
            a.box((0.06, 0.08, z - PROOF), (x, y, (z + PROOF) / 2), GREY)
        solid(a, (G0, G1), (y - 0.1, y + 0.1), (PROOF, e + h))
    for s in (-1, 1):
        a.collide_hull([(PM + s * u, y, z) for u, z in ((4.5, e), (4.5, e + 0.1), (0, e + h), (0, e + h + 0.1)) for y in (y0, y1)])
    # pyramid over the hall
    x0, x1, ya, yb = 45.5, 53.5, 94.0, 102.0
    tip = (49.5, 98.0, PROOF + 3.2)
    base = rect(x0, x1, ya, yb)
    for p, q in zip(base, base[1:] + base[:1]):
        z = PROOF + 0.9
        bar(a, p, q, PROOF - 0.1, PROOF + 0.2, 0.2, WHITE)
        bar(a, p, q, z - 0.1, z, 0.14, WHITE)
        for i in range(9):
            t = i / 8
            v = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            a.box((0.06, 0.06, 0.9), (*v, PROOF + 0.45), WHITE)
            if i % 2 == 0:
                a.tube([(*v, z), tip], 0.05, BLUE, seg=4)
        face(a, [(*p, z + 0.05), (*q, z + 0.05), (tip[0], tip[1], tip[2] + 0.06)], ((p[0] + q[0]) / 2 - tip[0], (p[1] + q[1]) / 2 - tip[1], 3), 'M_Polycarbonate')
    a.collide_hull([(*p, z) for p in base for z in (PROOF, PROOF + 0.9)] + [tip])
    # the canopy on the yard: white forks
    for x in (PM - 4.3, PM + 4.3):
        a.cyl(0.13, 2.9, (x, 133.0, 1.45), GREY, seg=10)
        solid(a, (x - 0.13, x + 0.13), (132.87, 133.13), (0, 2.9))
        for dx, dz in ((0.2 if x < PM else -0.2, e + 0.1), (3.9 if x < PM else -3.9, e + h - 0.15)):
            a.tube([(x, 133.0, 2.85), (x + dx, 133.4, dz)], 0.07, WHITE, seg=6)


# ---------------------------------------------------------------- checks, files, pictures

def ways():
    """name: half width, height, height at the start, points. Every room of STOPS is reached from the street."""
    m = 0.33
    out = {}
    door = [(MID, -14.0), (MID, 5.0), (MID, 11.5), (MID, 37.1)]

    def stairs(side, f0, f1):
        """From the corridor at floor f0 to the corridor at f1, on one side."""
        s0, s1 = BAND['S']
        ym = (s0 + s1) / 2
        lo, hi = (s0 + ym - 0.1) / 2, (ym + 0.1 + s1) / 2
        pts = []
        for f in range(min(f0, f1), max(f0, f1)):
            pts += [(side_x(side, 0.9), lo), (side_x(side, FAR - 1.1), lo), (side_x(side, FAR - 1.1), hi), (side_x(side, 0.9), hi)]
        return pts if f1 > f0 else pts[::-1]
    out['street, front door, corridor of the old wing'] = (m, 1.8, 0.0, door + [(MID, 84)])
    for side in (-1, 1):
        for f in (-1, 1, 2, 3, 4, 5):
            out['stairs {} to floor {}'.format('west' if side < 0 else 'east', f)] = (m, 1.8, F0, [(MID, 37.1)] + stairs(side, 0, f) + [(MID, 37.1), (MID, 84), (MID, 22), (MID, 14 if f != 0 else 22)][:3])
    for name, (where, way) in STOPS.items():
        if where == 'polo':
            out[name] = (m, 1.8, F0, [(POLO_DOOR, 21.5), (POLO_DOOR, 24.5), (way[0][0], 25.0 - 0.2), (way[0][0], 27.9), *way])
        elif where == 'meet':
            out[name] = (m, 1.8, F0, [(POLO_DOOR, 21.5), (POLO_DOOR, 50.8), (way[0][0], 50.8), *way])
        elif where == 'low':
            out[name] = (m, 1.8, F0, [(POLO_DOOR, 21.5), (POLO_DOOR, 61.6), (way[0][0], 61.6), *way])
        elif where == 'magna':
            t = math.radians(-120)
            u = (CIST[0] + 6.4 * math.cos(t), CIST[1] + 6.4 * math.sin(t))
            r = [(CIST[0] + 5.2 * math.cos(math.radians(b)), CIST[1] + 5.2 * math.sin(math.radians(b))) for b in range(-120, -271, -15)]
            out[name] = (m, 1.8, F0, [(POLO_DOOR, 21.5), (POLO_DOOR, 50.8), (35.0, 50.8), (35.0, 64.0), (34.75, 66.0), (34.75, 90.4), u, *r, (PM, 103.4), *way])
            c = [(CIST[0] + q * math.cos(math.radians(b)), CIST[1] + q * math.sin(math.radians(b))) for q, b in
                 [(5.2, 100), (5.2, 84), (2.9, 84), *[(2.86, b) for b in range(100, 326, 9)], (2.86, 335), (4.9, 335), (4.9, 270)]]
            out['down the stairs of the cistern, to the lowest corridor'] = (0.3, 1.8, L1, c + [(PM, 90.0), (PM, 70)])
        else:
            y = way[0][1]
            out[name + ' (floor {})'.format(where)] = (m, 1.8, LEVEL[where], [(MID, 22.0 if y > 22 or where else 22.0), *way])
    out['front steps, hall, corridor of the busts, old wing'] = (m, 1.8, 0.0, [(0, -14), (0, 21.5), (58, 21.5), (MID, 22)])
    for s in (-1, 1):
        out['great stairs ' + ('north' if s > 0 else 'south')] = (m, 1.8, F0, [(0, 10), (0, 17), (s * 12, 17), (s * 29.9, 17), (s * 29.9, 21.5)] + ([(58, 21.5), (MID, 22), (MID, 60)] if s > 0 else [(0, 21.5)]))
    out['back door, hall, galleries, front building'] = (m, 1.8, 0.0, [(39.2, 137), (39.2, 127), (40.6, 111), (40.6, 104.2), (44.5, 104), (44.5, 92.0), (41, 91.9), (41, 27.9), (41, 24.8), (POLO_DOOR, 24.5), (POLO_DOOR, 21.5)])
    out['ramp from the back, landing'] = (m, 1.8, P0, [(44.5, 92.5), (PM, 90.5), (PM, 87), (PM, 62)])
    out['down the stairs of the landing'] = (m, 1.8, L1, [(PM, 51), (PM, 62)])
    return out


def check_ways(assets):
    """Walks every way through the UCX_ shapes: a floor without holes or high steps, room around."""
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for a in assets:
        for i, o in enumerate(a._objects(False)):
            me, n = o.data, len(verts)
            if i:
                verts += [v.co.copy() for v in me.vertices]
                faces += [[n + k for k in f.vertices] for f in me.polygons]
            bpy.data.objects.remove(o)  # or the exported mesh would be called SM_....001
            bpy.data.meshes.remove(me)
    tree = BVHTree.FromPolygons(verts, faces)
    down, up, bad = Vector((0, 0, -1)), Vector((0, 0, 1)), []

    def walk(half, tall, z, points):
        for p, q in zip(points, points[1:]):
            d = math.dist(p, q)
            if d < 1e-3:
                continue
            n = max(1, int(d / 0.1))
            along = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized()
            for i in range(n + 1):
                at = Vector((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, z + 0.45))
                where = tuple(round(v, 2) for v in at)
                hit = tree.ray_cast(at, down, 0.9)[0]
                street = at.y < 12 or at.y > 129
                ground = hit.z if hit else 0.0 if street else None
                if ground is None or abs(ground - z) > 0.25:
                    return 'no floor at {} ({})'.format(where, ground)
                z = ground
                over = tree.ray_cast(Vector((at.x, at.y, z + 0.3)), up, tall - 0.3)[0]
                if over:
                    return 'only {:.2f} m high at {}'.format(over.z - z, where)
                for h in (0.5, 1.0, tall - 0.1):
                    for side in (Vector((-along.y, along.x, 0)), Vector((along.y, -along.x, 0)), along):
                        near = tree.ray_cast(Vector((at.x, at.y, z + h)), side, half)
                        if near[0]:
                            return '{:.2f} m from a wall at {}, height {}'.format(near[3], where, h)
    todo = ways()
    for name, way in todo.items():
        wrong = walk(*way)
        if wrong:
            print('   BLOCKED ' + name + ': ' + wrong)
            bad.append(name)
    print('   ways open: {} of {}'.format(len(todo) - len(bad), len(todo)))
    missing = {r[0] for r in ROOMS.values()} - {n.split(' (')[0] for n in STOPS} - {'SALA STUDIO'}
    assert not missing, missing
    return bad


def build():
    outer, wing, new, ch = (Asset(OUTER, 'Landmarks', 190000), Asset(WING, 'Landmarks', 190000), Asset(POLO, 'Landmarks', 120000),
                            Asset(SEATS, 'Landmarks', 260000, collision=False))
    outside(outer)
    front_inside(wing, ch)
    wing_shell(wing)
    for f in range(-1, 6):
        wing_floor(wing, ch, f)
    glass_block(wing, ch)
    polo(new, ch)
    return outer, wing, new, ch


def placement():
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    at = dict(at=[round(v, 2) for v in C], front=list(FRONT))

    def out(points):
        return [[round(v, 2) for v in world(*p)] for p in points]
    old['landmarks'][OUTER] = dict(at, hides='Poveri_Vecchi', replacesLandmarks=['sme'])
    old['landmarks'][WING] = dict(at, opening=out(rect(NX0 + 0.1, NX1 - 0.1, NY0 + 0.1, NY1 - 0.1)))
    # the ground goes 20 cm under the floor of the hall: with the same edge a slit stayed open at the back doors
    under = [(x + (0.2 if x < 40 else -0.2), y - 0.2 if y > 100 else y) for x, y in TAIL]
    # the small house behind the south wing is an ordinary building of the map: a volume of its own, hidden with this mesh
    old['landmarks'][POLO] = dict(at, hides='Casa_Vecchiaia', replaces=[[187.0, 1024.67]], opening=out([(PX0, 24.3), (PX1, 24.3), *under[::-1], (PX0, 89.0)]))
    old['landmarks'][SEATS] = dict(at)
    yard = [(-142, RAIL_Y - 0.4), (176, RAIL_Y - 0.4), (177, 91), (62.6, 133.6), (-75, 126), (-177, 95), (-176, 12.5), (-142, 12)]
    lights = [[*(round(v, 2) for v in world(x, y)), round(z, 2), cd, reach] for x, y, z, cd, reach in LAMPS]
    trees = {'SM_Tree_Platanus_A': [], 'SM_Tree_Tilia_B': []}
    for i, (x, y) in enumerate([(-52, -6), (-40, -7), (-28, -6), (24, -7), (36, -6), (108, 2), (120, 0), (132, 3), (-106, 3), (-118, 1), (-130, 3)]):
        trees['SM_Tree_Platanus_A'].append([*(round(v, 2) for v in world(x, y)), (i * 77) % 360, round(0.8 + 0.05 * (i % 4), 2)])
    for i, (x, y) in enumerate([(-48, 40), (-36, 52), (-50, 66), (-28, 72), (108, 56), (122, 66), (112, 80), (130, 50), (-108, 52), (-124, 66), (-110, 80), (76, 121)]):
        trees['SM_Tree_Tilia_B'].append([*(round(v, 2) for v in world(x, y)), (i * 53) % 360, round(0.8 + 0.06 * (i % 4), 2)])
    clear = [[*(round(v, 2) for v in world(x, y)), r] for x, y, r in ((0, -15, 5.0), (MID, -15, 5.0), (38, 134.5, 4.0), (47, 134.5, 3.0))]
    old['props'][OUTER] = dict(instead=out(yard), keepClear=clear, lights=lights, instances=trees)
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Above': ((0, 40, 0), (150, -190, 130), 30),
    'Back_Above': ((40, 60, 5), (90, 235, 90), 30),
    'Front': ((0, 0, 13), (-6, -58, 1.8), 20),
    'Wing': ((MID, 12, 12), (MID - 8, -26, 1.8), 18),
    'Back': ((46, 120, 6), (46, 160, 1.8), 20),
    'Hall': ((0, 30, 3.2), (0, 1.6, 2.9), 17),
    'Busts': ((60, 21.5, 2.8), (14.5, 21.5, 2.9), 20),
    'Great_Stairs': ((24, 17, 6), (11, 17.3, 2.9), 18),
    'Wing_Corridor': ((MID, 90, 2.4), (MID, 14, 2.9), 20),
    'Aula_05': ((66, 57, 2.2), (72, 41, 2.9), 17),
    'Aula_01': ((66, 57, -2.2), (73, 40.8, -1.6), 17),
    'Library': ((87, 60, -2.2), (81, 40.6, -1.6), 17),
    'Aula_Jona': ((76, 111, 1.4), (83, 94.2, 2.9), 16),
    'Informatica': ((66, 57, 5.8), (73, 41, 6.4), 17),
    'Bar': ((90, 17, 2.3), (80.4, 14, 2.8), 18),
    'Polo_Corridor': ((PM, 60, -1.5), (PM, 27.4, 1.85), 18),
    'Polo_Landing': ((PM, 80, -0.6), (35.0, 50.6, -1.6), 17),
    'Polo_Hall': ((PM, 129, 1.6), (44.5, 95, 1.85), 17),
    'Aula_Verde': ((25, 62, -1.8), (26.5, 88, 1.95), 17),
    'Aula_Rossa': ((25, 40, -1.0), (29, 51.5, -1.6), 17),
    'Cistern': ((PM, 97, -2.4), (33.6, 94.2, -1.6), 15),
    'Aula_Magna': ((47, 128, -2), (45, 108.4, -1.6), 16),
    'Aula_Rosa': ((25, 87, -6), (32.4, 65, -5.7), 16),
    'Cafeteria': ((25, 30, -6.4), (32, 58.6, -5.7), 16),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []  # views to draw; `none`: only the files
    nt.reset()
    made = build()
    for o in made:
        print('  ', o.name, sum(len(f.verts) - 2 for f in o.bm.faces), 'triangles,', len(o.ucx), 'collision shapes')
    print('  ', len(LAMPS), 'lamps')
    bad = check_ways(made)
    assert not bad or 'draft' in args, bad
    if not args or 'none' in args:  # with a list of views nothing is written but the pictures
        for o in made:
            o.export()
        placement()
        nt.write_qa('A7_SME', made)
    for o in made:
        o.place()
    if not args or 'none' in args:
        nt.save('SME')
    if 'none' in args:
        return
    wanted = [v for v in args if v != 'draft']
    if args == ['draft']:
        return
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, 60), ground=False)
    for x, y, z, cd, _r in LAMPS:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size = cd * 8, 0.3
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z - 0.2)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not wanted or name in wanted:
            nt.camera(target, eye, lens)
            draft = 'draft' in args
            nt.render(nt.ART / 'renders' / 'A7_SME_{}.jpg'.format(name), (720, 480) if draft else (1200, 800), 8 if draft else 16)


if __name__ == '__main__':
    main()
