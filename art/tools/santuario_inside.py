"""Inside of the Santuario di Santa Rita (A5): SM_Santuario_Inside, drawn and exported by build_santuario.py.

Sources, only looked at: the parish's leaflet and its page "Il santuario" (srita.it, kept by the Internet Archive: text
and photographs of nave, crossing, high altar, organ, chapel of the Sacred Heart, confessionals), MuseoTorino (three
naves of four bays, eight-sided dome on massive piers), Piemonte Sacro, "Santa Rita, interno, organo Zanin" (Wikimedia Commons).
From them: round marble columns with white capitals, banded arches, painted vaults with gold stars; piers with mosaics
of the virtues over panels of green marble; apse in grey-green marble, gold band with the lambs, Crucifixion in the
vault; canopy on four columns with the painting of the saint in a gold frame, old altar behind the priests' seats, new altar and ambo of
white marble, green steps; organ of 1990 in the left arm of the transept, altar of the Consolata with two mosaics and the font in the right one; chapel of the
Sacred Heart left of the choir, way to the sacristy on the right; six walnut confessionals; pipes of the first organ over the entrance;
gilded lamps in the arches; marble rail near the entrance; silver statue of the saint, 2.5 m, by the entrance; no pulpit (removed).
Invented details: every measure (read off the photographs against the outline of the map), pattern of the floor, number of
pews and pipes, the ways the virtues are paired, all the drawings of mosaics, glass and paintings (new, simplified, on the
real subjects), the low dome (the real one is taller, inside the lantern), the flat ceilings of the aisles, the first bay by the entrance, narrower
because of the tower. Left out: chapel of the Grazie, sacristy, gallery behind the altar, crypt.

Frame and pivot of build_santuario.py: x along the front, y inwards.
"""
import json
import math

import bpy

import build_pala_inalpi as pala
import nt_art as nt
from build_santuario import AISLE, BAYS, DOOR, FLOOR, MID, NAVE, SIDE, Church, arc

NAME = 'SM_Santuario_Inside'
C, FRONT = (-2.4, 41.0), (-0.362, -0.932)
ALONG = (FRONT[1], -FRONT[0])
CREAM, ROSE, GREEN, GREY, WHITE = 'M_Marble_Cream', 'M_Marble_Rose', 'M_Marble_Green', 'M_Marble_Cipollino', 'M_Marble_White'
GOLD, VAULT, GLASS, VIRTUES, PAINT = 'M_Mosaic_Gold', 'M_Vault_Painted', 'M_Stained_Glass', 'M_Mosaic_Virtues', 'M_Church_Paintings'
WOOD, WALNUT, BRONZE, PIPE, BULB, RED = 'M_Wood_Bench', 'M_Paint_Maroon', 'M_Metal_Bronze', 'M_Paint_Silver', 'M_Light_White', 'M_Paint_Red'
LAMPS = []
PRES = FLOOR + 0.32  # the presbytery


def world(x, y):
    return C[0] + ALONG[0] * x - FRONT[0] * y, C[1] + ALONG[1] * x - FRONT[1] * y


def solid(a, x0, x1, y0, y1, z0, z1, mat, hard=True, **kw):
    x0, x1 = sorted((x0, x1))
    a.on().block(x0, x1, y0, y1, z0, z1, mat, **kw)
    if hard:
        a.collide((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def face(a, centre, facing, w, z0, z1, mat, rect=(0, 0, 1, 1), arch=False):
    """A flat picture on a wall: centre [x, y], the way it looks, width, heights, part of the texture; arch: round top."""
    fx, fy = facing
    rx, ry = -fy, fx  # to the right of who looks at it
    u0, v0, u1, v1 = rect
    if arch:
        r = w / 2
        pts = [(-r, z0), (r, z0)] + arc(0, r, z1 - r, 12)
    else:
        pts = [(-w / 2, z0), (w / 2, z0), (w / 2, z1), (-w / 2, z1)]
    a.on().quad([(centre[0] + rx * p, centre[1] + ry * p, z) for p, z in pts], mat,
                uvs=[(u0 + (u1 - u0) * (p / w + 0.5), v0 + (v1 - v0) * (z - z0) / (z1 - z0)) for p, z in pts])


def skin(a, rows, mat, towards, uvs=None):
    """A curved surface that is seen from the point `towards`."""
    i, k = min(len(rows) // 2, len(rows) - 2), len(rows[0]) // 2
    k = min(k, len(rows[0]) - 2)
    p, q, s = (nt.Vector(v) for v in (rows[i][k], rows[i][k + 1], rows[i + 1][k]))
    out = (q - p).cross(s - p).dot(nt.Vector(towards) - p) < 0
    a.on().grid(rows, mat, uvs=uvs, flip=out)


def voussoirs(a, frame, o, r, spring, depth, n=15, wide=0.42):
    """Arch in blocks of two marbles, in the frame (x, y, z, turn), opening in the plane x z."""
    a.on(*frame)
    out, inn = arc(o, r + wide, spring, n), arc(o, r - 0.02, spring, n)
    for i in range(n):
        a.prism([out[i], out[i + 1], inn[i + 1], inn[i]], depth, CREAM if i % 2 == 0 else ROSE, axis='y')
    a.on()


def capital(a, x, y, w, z0, z1, mat=WHITE):
    """Leafy capital made simple: a flared block, two rows of leaves, volutes on the corners, a slab."""
    a.on(x, y)
    h = z1 - z0
    k = math.sqrt(0.5)
    a.cyl(w * 0.98 * k, h * 0.8, (0, 0, z0 + h * 0.4), mat, seg=4, r2=w * 1.32 * k, rot=(0, 0, 45), smooth=False)
    a.block(-w * 0.72, w * 0.72, -w * 0.72, w * 0.72, z1 - h * 0.2, z1, mat, bevel=0.02)
    a.block(-w * 0.55, w * 0.55, -w * 0.55, w * 0.55, z0 - 0.05, z0 + 0.03, mat)
    for turn in range(4):
        a.on(x, y, 0, 90 * turn)
        for row, m in ((0.08, 3), (0.36, 2)):
            for i in range(m):
                c = (i - (m - 1) / 2) * w * 0.32
                d = w * (0.5 + 0.13 * (row + 0.25))
                a.prism([(c - w * 0.13, z0 + h * row), (c + w * 0.13, z0 + h * row), (c + w * 0.1, z0 + h * (row + 0.22)), (c, z0 + h * (row + 0.33)),
                         (c - w * 0.1, z0 + h * (row + 0.22))], 0.07, mat, axis='y', at=(0, -d, 0))
        a.cyl(w * 0.13, 0.09, (-w * 0.6, -w * 0.6, z0 + h * 0.68), mat, axis='y', seg=10, rot=(0, 0, 45))
    a.on()


def column(a, x, y):
    a.on().block(x - 0.5, x + 0.5, y - 0.5, y + 0.5, FLOOR, FLOOR + 0.18, WHITE, bevel=0.02)
    a.on(x, y).lathe([(0.48, FLOOR + 0.18), (0.5, FLOOR + 0.26), (0.4, FLOOR + 0.36), (0.44, FLOOR + 0.42), (0.37, FLOOR + 0.5)], (0, 0, 0), WHITE, seg=20)
    a.lathe([(0.37, FLOOR + 0.5), (0.37, 2.0)], (0, 0, 0), ROSE, seg=20)
    a.lathe([(0.37, 1.98), (0.41, 2.02), (0.41, 2.12), (0.36, 2.16)], (0, 0, 0), WHITE, seg=20)
    a.lathe([(0.36, 2.14), (0.33, 4.25)], (0, 0, 0), ROSE, seg=20)
    capital(a, x, y, 0.74, 4.25, 5.0)
    a.collide((0.8, 0.8, 5.0 - FLOOR), (x, y, (5.0 + FLOOR) / 2))


def inlay(a, x, y, facing, w, z0, z1):
    """Long hexagon of green marble around small dark and light diamonds."""
    fx, fy = facing
    a.on(x, y, 0, math.degrees(math.atan2(fx, -fy)))
    zm, h, s = (z0 + z1) / 2, (z1 - z0) / 2, w * 0.36
    hexa = lambda k: [(-s * k, zm - h * 0.62), (0, zm - h * (0.62 + 0.38 * k)), (s * k, zm - h * 0.62), (s * k, zm + h * 0.62), (0, zm + h * (0.62 + 0.38 * k)), (-s * k, zm + h * 0.62)]  # noqa: E731
    a.prism(hexa(1), 0.03, GREEN, axis='y').prism(hexa(0.62), 0.045, WHITE, axis='y')
    for i in range(3):
        z = zm + (i - 1) * h * 0.46
        a.prism([(-s * 0.4, z), (0, z - h * 0.17), (s * 0.4, z), (0, z + h * 0.17)], 0.06, GREEN if i % 2 == 0 else ROSE, axis='y')
    a.on()


def pier(a, x, y, w, top, faces, first=0, wy=None):
    """Square pier: yellow base, panel of green marble, frieze, mosaic of a virtue, capital. faces: the sides one sees."""
    wy = wy or w
    solid(a, x - w / 2, x + w / 2, y - wy / 2, y + wy / 2, FLOOR, top - 0.8, CREAM)
    for k, (out, z1) in enumerate(((0.14, 0.2), (0.09, 0.42), (0.05, 0.55))):
        a.on().block(x - w / 2 - out, x + w / 2 + out, y - wy / 2 - out, y + wy / 2 + out, FLOOR, FLOOR + z1, 'M_Plaster_Ochre' if k else GREEN, bevel=0.02)
    a.on().block(x - w / 2 - 0.05, x + w / 2 + 0.05, y - wy / 2 - 0.05, y + wy / 2 + 0.05, 2.7, 2.95, WHITE, bevel=0.03)
    capital(a, x, y, min(w, wy), top - 0.8, top)
    for i, (fx, fy) in enumerate(faces):
        wide = wy if fx else w
        d = (w if fx else wy) / 2
        inlay(a, x + fx * d, y + fy * d, (fx, fy), wide, 1.0, 2.62)
        k = (first + i) % 4
        z1 = top - 1.0
        for s in (-1, 1):  # thin frame
            a.on(x + fx * d, y + fy * d, 0, math.degrees(math.atan2(fx, -fy)))
            u = sorted((s * wide * 0.36, s * wide * 0.43))
            a.block(*u, -0.03, 0.02, 3.1, z1, WHITE)
        face(a, (x + fx * (d + 0.012), y + fy * (d + 0.012)), (fx, fy), wide * 0.72, 3.1, z1, VIRTUES, (k / 4, 0, (k + 1) / 4, 1))


def lamp(a, x, y, z, top, hang=True):
    """Gilded lamp: leaves around the stem, eight arms with a globe, one globe below."""
    a.on(x, y)
    a.cyl(0.025, top - z - 0.5, (0, 0, (top + z + 0.5) / 2), GOLD, seg=6)
    a.lathe([(0.03, z - 0.32), (0.13, z - 0.22), (0.05, z - 0.1), (0.2, z), (0.06, z + 0.15), (0.05, z + 0.3), (0.2, z + 0.62), (0.05, z + 0.6), (0.04, z + 0.75),
             (0.14, z + 1.02), (0.03, z + 1.0)], (0, 0, 0), GOLD, seg=10)
    a.lathe([(0.0, z - 0.5), (0.08, z - 0.45), (0.08, z - 0.37), (0.0, z - 0.32)], (0, 0, 0), BULB, seg=8)
    for i in range(8):
        u = math.pi * i / 4
        c, s = math.cos(u), math.sin(u)
        a.tube([(0.1 * c, 0.1 * s, z - 0.1), (0.38 * c, 0.38 * s, z - 0.06), (0.52 * c, 0.52 * s, z + 0.24)], 0.035, GOLD, seg=5)
        a.lathe([(0.0, z + 0.24), (0.07, z + 0.29), (0.07, z + 0.36), (0.0, z + 0.41)], (0.52 * c, 0.52 * s, 0), BULB, seg=8)
    a.on()
    LAMPS.append((x, y, z - 0.75, 55, 12))


def floor(a):
    a.on()
    z = FLOOR + 0.004
    a.block(-12.0, 12.0, -0.3, 36.0, FLOOR - 0.05, FLOOR, CREAM)
    a.block(-3.6, 3.6, 36.0, 41.3, FLOOR - 0.05, FLOOR, CREAM)
    for s in (-1, 1):
        a.block(*sorted((s * 6.0, s * 11.2)), 36.0, 38.7, FLOOR - 0.05, FLOOR, CREAM)

    def flat(pts, mat, dz=0.0):
        a.quad([(x, y, z + dz) for x, y in pts], mat)

    def ring(cx, cy, r0, r1, mat, n=28):
        for i in range(n):
            u, v = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            flat([(cx + r0 * math.cos(u), cy + r0 * math.sin(u)), (cx + r1 * math.cos(u), cy + r1 * math.sin(u)),
                  (cx + r1 * math.cos(v), cy + r1 * math.sin(v)), (cx + r0 * math.cos(v), cy + r0 * math.sin(v))], mat, 0.004)
    for y0, y1 in ((6.2, 23.8),):  # the way in the middle: long strips and a rose in each bay
        for x in (-1.0, 0.86):
            flat([(x, y0), (x + 0.14, y0), (x + 0.14, y1), (x, y1)], GREEN)
    for y in (8.3, 13.3, 18.3):
        flat([(-0.8, y), (0, y - 1.5), (0.8, y), (0, y + 1.5)], ROSE)
        ring(0, y, 0.36, 0.5, GREEN)
        ring(0, y, 0.0, 0.3, GREY, 14)
    # the crossing: a great square on its corner, circles in it
    cy, k = 27.2, 2.5
    flat([(-5.0, 24.9), (5.0, 24.9), (5.0, 29.5), (-5.0, 29.5)], ROSE)
    flat([(-k * 1.8, cy), (0, cy - 2.2), (k * 1.8, cy), (0, cy + 2.2)], GREEN, 0.001)
    flat([(-k * 1.62, cy), (0, cy - 1.98), (k * 1.62, cy), (0, cy + 1.98)], CREAM, 0.002)
    ring(0, cy, 1.05, 1.2, GREEN)
    ring(0, cy, 0.6, 0.72, GREEN)
    ring(0, cy, 0.0, 0.5, ROSE, 14)
    for s in (-1, 1):
        ring(s * 2.6, cy, 0.4, 0.5, GREEN, 18)
        for y in (6.0, 11.0, 16.0, 21.0):  # aisles
            c = s * 8.9
            flat([(c - 2.2, y + 0.1), (c, y - 1.9), (c + 2.2, y + 0.1), (c, y + 2.1)], ROSE)
            flat([(c - 1.7, y + 0.1), (c, y - 1.45), (c + 1.7, y + 0.1), (c, y + 1.65)], GREY, 0.001)


def walls(a):
    a.on()
    # end wall of the nave, with the way in; it hides the tower's foot
    a.arcade(-5.2, 5.2, FLOOR, 13.9, 5.43, 0.14, [DOOR], CREAM)
    for x0, x1 in ((-5.2, -1.45), (1.45, 5.2)):
        a.collide((x1 - x0, 0.14, 8), ((x0 + x1) / 2, 5.38, 4))
    voussoirs(a, (0, 5.49, 0, 0), 0, 1.5, 3.35, 0.12, n=11, wide=0.3)
    for s in (-1, 1):
        turn = 90
        # nave arcade: a painted skin on both sides, two-coloured arches
        for x, top in ((5.18, 8.6), (5.92, 8.15)):
            a.on(s * x, 0, 0, turn)
            a.arcade(5.45, 24.0, 5.0, top, 0, 0.04, BAYS, VAULT)
        for o, r, spring in BAYS:
            voussoirs(a, (s * 5.55, 0, 0, turn), o, r, spring, 0.84)
        a.on()
        for y0, y1 in ((5.45, 24.0),):  # cornice where the vault begins
            solid(a, s * 5.0, s * 5.2, y0, y1, 8.0, 8.3, WHITE, hard=False, bevel=0.03)
        solid(a, s * 5.14, s * 5.96, 5.45, 5.99, FLOOR, 5.0, CREAM, hard=False)
        # aisle wall: marble below, painted above, a moulding between
        w = 11.97
        a.on().quad([(s * w, 3.1, FLOOR), (s * w, 24.0, FLOOR), (s * w, 24.0, 3.2), (s * w, 3.1, 3.2)][::s], CREAM)
        a.quad([(s * w, 3.1, 3.2), (s * w, 24.0, 3.2), (s * w, 24.0, 8.15), (s * w, 3.1, 8.15)][::s], VAULT)
        solid(a, s * 11.85, s * 12.0, 3.1, 24.0, 3.15, 3.32, WHITE, hard=False, bevel=0.02)
        a.on().block(*sorted((s * 11.9, s * 12.0)), 3.1, 24.0, FLOOR, FLOOR + 0.35, GREEN)
        for y in (8.3, 13.3, 18.3):  # pilasters facing the columns, arches across the aisle
            solid(a, s * 11.6, s * 12.0, y - 0.35, y + 0.35, FLOOR, 4.3, CREAM)
            inlay(a, s * 11.6, y, (-s, 0), 0.7, 1.0, 2.9)
            capital(a, s * 11.85, y, 0.66, 4.3, 5.0)
            o = s * 8.75
            a.on().arcade(*sorted((s * 5.9, s * 12.0)), 5.0, 8.15, y, 0.5, [(o, 2.65, 5.1)], VAULT)
            voussoirs(a, (0, y, 0, 0), o, 2.65, 5.1, 0.6, wide=0.36)
        for y0, y1 in ((3.1, 8.05), (8.55, 13.05), (13.55, 18.05), (18.55, 24.0)):  # the painted ceiling of each bay (low vaults in the real church)
            cx, cy, z = s * 8.75, (y0 + y1) / 2, 8.12
            a.on().quad([(s * 5.9, y0 - 0.3, z), (s * 12, y0 - 0.3, z), (s * 12, y1 + 0.3, z), (s * 5.9, y1 + 0.3, z)][::-s], VAULT)
            for r, mat, w in ((2.0, GREEN, 0.05), (1.82, GOLD, 0.03), (0.6, ROSE, 0.05)):  # painted rings, one inside the other
                a.tube([(cx + r * math.cos(math.pi * q / 14), cy + r * math.sin(math.pi * q / 14), z) for q in range(28)], w, mat, seg=4, closed=True)
        # stained glass: the life of the saint, one window for each bay of the aisles
        for y in (5.8, 10.8, 15.8, 20.8):
            face(a, (s * 11.94, y), (-s, 0), 1.7, 3.5, 6.75, GLASS, arch=True)
            for q in (-1, 1):
                a.on().block(*sorted((s * 11.86, s * 11.97)), *sorted((y + q * 0.85, y + q * 0.97)), 3.4, 5.9, WHITE)
        # front of the aisle: the bronze door of the side, closed
        a.on().quad([(s * 5.9, 2.47, FLOOR), (s * 9.7, 2.47, FLOOR), (s * 9.7, 2.47, 8.15), (s * 5.9, 2.47, 8.15)][::-s], VAULT)
        a.quad([(s * 9.7, 3.12, FLOOR), (s * 12, 3.12, FLOOR), (s * 12, 3.12, 8.15), (s * 9.7, 3.12, 8.15)][::-s], VAULT)
        solid(a, s * 9.54, s * 9.86, 2.45, 3.14, FLOOR, 8.15, CREAM, hard=False)
        solid(a, s * 6.2, s * 7.7, 2.47, 2.56, FLOOR, 2.75, BRONZE, hard=False)
        solid(a, s * 6.05, s * 7.85, 2.47, 2.6, 2.75, 2.95, WHITE, hard=False)


def nave_vault(a):
    r, spring = 5.0, 8.3
    n = 14
    rows = [[(r * math.cos(math.pi * i / n), y, spring + r * math.sin(math.pi * i / n)) for i in range(n + 1)] for y in (5.45, 8.3, 13.3, 18.3, 24.0)]
    skin(a, rows, VAULT, (0, 14, 3))
    for y in (8.3, 13.3, 18.3, 23.7):
        voussoirs(a, (0, y, 0, 0), 0, r - 0.22, spring, 0.55, n=21, wide=0.24)
    # transept: a vault over each arm, walls painted above the marble
    r, spring, cy = 4.2, 8.6, 29.05
    for s in (-1, 1):
        rows = [[(x, cy + r * math.cos(math.pi * i / n), spring + r * math.sin(math.pi * i / n)) for i in range(n + 1)] for x in (s * 5.0, s * 8.5, s * 12.0)]
        skin(a, rows, VAULT, (s * 8, cy, 3))
        a.on().quad([(s * 11.97, 24.6, FLOOR), (s * 11.97, 33.7, FLOOR), (s * 11.97, 33.7, 13), (s * 11.97, 24.6, 13)][::s], VAULT)
        a.on(s * 5.1, 0, 0, 90)
        a.arcade(24.6, 33.7, 7.6, 13.6, 0, 0.3, [(cy, r - 0.05, spring)], VAULT)
        voussoirs(a, (s * 5.1, 0, 0, 90), cy, r - 0.05, spring, 0.5, n=21)
        a.on()
        for y0, y1 in ((24.6, 24.85), (33.25, 33.7)):  # walls beside the arches, under the vault
            a.block(*sorted((s * 5.0, s * 12.0)), y0, y1, 8.3, 8.6, WHITE, bevel=0.03)
    for y, side, opens in ((24.62, 1, [(-AISLE[0], *AISLE[1:]), NAVE, AISLE]), (33.68, -1, [(-SIDE[0], *SIDE[1:]), MID, SIDE])):
        a.on().arcade(-12.0, 12.0, FLOOR, 13.6, y, 0.04, opens, VAULT)
        for o, r_, spring_ in opens:
            voussoirs(a, (0, y, 0, 0), o, r_, spring_, 0.16, n=21 if r_ > 3 else 15)
    voussoirs(a, (0, 24.0, 0, 0), 0, NAVE[1], NAVE[2], 0.5, n=21)
    # ceiling of the crossing with the eight-sided dome
    z, cy, r8, m = 13.55, 29.1, 4.0, 8
    eight = [(r8 * math.cos(math.pi * (2 * i + 1) / m), cy + r8 * math.sin(math.pi * (2 * i + 1) / m)) for i in range(m)]
    square = [(5.0, 33.72), (-5.0, 33.72), (-5.0, 24.6), (5.0, 24.6)]
    for q in range(4):  # corner pieces and the strips between them
        p0, p1 = eight[(2 * q) % 8], eight[(2 * q + 1) % 8]
        c = square[q]
        d = square[(q + 3) % 4]
        a.quad([(*p1, z), (*p0, z), (*c, z)], VAULT)
        a.quad([(*p0, z), (*eight[(2 * q - 1) % 8], z), (*d, z), (*c, z)], VAULT)
    rows = [[(x * math.cos(t), cy + (y - cy) * math.cos(t), z + 2.2 * math.sin(t)) for x, y in eight + eight[:1]] for t in [math.pi / 2 * i / 6 for i in range(6)] + [1.54]]
    skin(a, rows, VAULT, (0, cy, 3))
    for i in range(m):
        path = [(x * math.cos(t) * 0.985, cy + (y - cy) * math.cos(t) * 0.985, z + 2.15 * math.sin(t)) for t in [1.5 * k / 6 for k in range(7)] for x, y in [eight[i]]]
        a.tube(path, 0.09, ROSE, seg=5)
        p, q = eight[i], eight[(i + 1) % m]
        a.tube([(*p, z), (*q, z)], 0.12, WHITE, seg=6)


def round_wall(a, cx, cy, r, z0, z1, mat, uv=None, n=16):
    rows = [[(cx + r * math.cos(math.pi * (1 - i / n)), cy + r * math.sin(math.pi * (1 - i / n)), z) for i in range(n + 1)] for z in (z0, z1)]
    skin(a, rows, mat, (cx, cy, (z0 + z1) / 2))


def conch(a, cx, cy, r, z, mat, rect=None, n=16, m=8):
    rows, uvs = [], []
    for k in range(m + 1):
        t = math.pi / 2 * min(k / m, 0.985)
        rows.append([(cx + r * math.cos(t) * math.cos(math.pi * (1 - i / n)), cy + r * math.cos(t) * math.sin(math.pi * (1 - i / n)), z + r * math.sin(t)) for i in range(n + 1)])
        if rect:  # the picture as one sees it from the nave
            u0, v0, u1, v1 = rect
            uvs.append([(u0 + (u1 - u0) * (0.5 - 0.5 * math.cos(t) * math.cos(math.pi * i / n)), v0 + (v1 - v0) * math.sin(t)) for i in range(n + 1)])
    skin(a, rows, mat, (cx, cy, z), uvs or None)


def statue(a, x, y, z, high, mat, turn=0):
    """A nun in a long habit, hands joined over a cross."""
    k = high / 2.5
    a.on(x, y, z, turn)
    a.lathe([(0.46 * k, 0), (0.42 * k, 0.5 * k), (0.33 * k, 1.2 * k), (0.31 * k, 1.6 * k), (0.34 * k, 1.85 * k), (0.2 * k, 2.03 * k), (0.12 * k, 2.08 * k)], (0, 0, 0), mat, seg=16)
    a.lathe([(0.1 * k, 2.02 * k), (0.21 * k, 2.12 * k), (0.21 * k, 2.32 * k), (0.12 * k, 2.46 * k), (0, 2.5 * k)], (0, 0.03 * k, 0), mat, seg=14)
    for s in (-1, 1):
        a.tube([(s * 0.33 * k, 0, 1.82 * k), (s * 0.38 * k, -0.16 * k, 1.45 * k), (s * 0.05 * k, -0.4 * k, 1.5 * k)], 0.09 * k, mat, seg=7)
    a.box((0.05 * k, 0.05 * k, 0.6 * k), (0, -0.46 * k, 1.62 * k), GOLD).box((0.3 * k, 0.05 * k, 0.05 * k), (0, -0.46 * k, 1.74 * k), GOLD)
    a.on()


def choir(a):
    # steps of green marble, polychrome floor, the platform of the altar
    for i in range(2):
        solid(a, -4.85, 4.85, 29.9 + 0.4 * i, 34.0, FLOOR, FLOOR + 0.16 * (i + 1), GREEN)
    solid(a, -3.6, 3.6, 34.0, 37.6, FLOOR, PRES, GREEN)
    n = 10
    a.on().prism([(3.6 * math.cos(math.pi * i / n), 37.6 + 3.6 * math.sin(math.pi * i / n)) for i in range(n + 1)], PRES - FLOOR, GREEN, axis='z', at=(0, 0, (PRES + FLOOR) / 2))
    a.collide((7.2, 3.6, PRES - FLOOR), (0, 39.4, (PRES + FLOOR) / 2))
    a.quad([(x, y, PRES + 0.004) for x, y in ((-4.5, 30.7), (4.5, 30.7), (4.5, 33.6), (-4.5, 33.6))], ROSE)
    for i in range(9):
        x = -4.0 + i
        a.quad([(x + u, 30.95 + v, PRES + 0.007) for u, v in ((-0.4, 0), (0, -0.2), (0.4, 0), (0, 0.2))], CREAM)
    solid(a, -2.1, 2.1, 31.3, 33.5, PRES, PRES + 0.16, GREEN)
    top = PRES + 0.16
    # new altar: one block of white marble with a carved procession
    solid(a, -1.25, 1.25, 31.8, 32.7, top, top + 0.98, WHITE, bevel=0.05)
    for i in range(12):
        x = -0.98 + 0.178 * i
        a.on().lathe([(0.075, top + 0.12), (0.055, top + 0.5), (0.03, top + 0.62), (0.05, top + 0.68), (0.0, top + 0.76)], (x, 31.79, 0), WHITE, seg=8)
    for s in (-1, 1):
        for x, y in ((1.5, 31.9), (1.72, 32.5)):  # candlesticks
            a.on().lathe([(0.16, top), (0.13, top + 0.06), (0.04, top + 0.16), (0.035, top + 0.5), (0.06, top + 0.55), (0.03, top + 0.62), (0.03, top + 0.95), (0.1, top + 1.02),
                          (0.1, top + 1.05)], (s * x, y, 0), BRONZE, seg=10)
            a.cyl(0.045, 0.22, (s * x, y, top + 1.16), WHITE, seg=10)
    # ambo on the left, processional cross on the right
    solid(a, -4.1, -3.3, 30.35, 31.05, FLOOR + 0.32, PRES + 1.12, WHITE, bevel=0.05)
    a.on(-3.7, 30.7, PRES + 1.2).box((0.75, 0.62, 0.08), (0, 0, 0), WHITE, rot=(-18, 0, 0))
    a.on().lathe([(0.2, PRES), (0.06, PRES + 0.15), (0.03, PRES + 0.3), (0.03, PRES + 1.5)], (3.0, 32.9, 0), BRONZE, seg=10)
    a.box((0.14, 0.06, 1.2), (3.0, 32.9, PRES + 2.1), WALNUT).box((0.8, 0.06, 0.14), (3.0, 32.9, PRES + 2.25), WALNUT)
    a.tube([(2.68, 32.84, PRES + 2.34), (3.0, 32.84, PRES + 2.22), (3.32, 32.84, PRES + 2.34)], 0.03, WHITE, seg=6)
    a.box((0.13, 0.06, 0.75), (3.0, 32.84, PRES + 1.9), WHITE, bevel=0.02)
    # old altar, the back of the priests' seats
    y = 36.4
    solid(a, -2.0, 2.0, y, y + 1.0, PRES, PRES + 1.25, WHITE, bevel=0.03)
    a.on()
    for x0, x1 in ((-1.95, -1.35), (1.35, 1.95)):
        a.block(x0, x1, y - 0.04, y, PRES + 0.25, PRES + 1.1, ROSE).block(x0 + 0.13, x1 - 0.13, y - 0.06, y, PRES + 0.4, PRES + 0.95, GREEN)
    a.block(-1.25, 1.25, y - 0.05, y, PRES + 0.95, PRES + 1.12, GREEN)
    a.block(-1.1, 1.1, y - 0.12, y, PRES, PRES + 0.85, WOOD)
    for x in (-0.72, 0, 0.72):
        solid(a, x - 0.31, x + 0.31, y - 0.6, y - 0.12, PRES, PRES + 0.45, WOOD)
    solid(a, -1.7, 1.7, y + 0.25, y + 1.0, PRES + 1.25, PRES + 1.65, ROSE)
    # canopy: four columns, a gallery of small arches, a gable; the saint in a gold frame
    z0 = PRES + 1.65
    cy = y + 1.15
    for x in (-1.25, 1.25):
        for yy in (y + 0.5, y + 1.8):
            a.on().block(x - 0.22, x + 0.22, yy - 0.22, yy + 0.22, z0 - 1.65 if yy > y + 1 else z0, z0 + 0.45, WHITE, bevel=0.02)
            a.cyl(0.14, 2.2, (x, yy, z0 + 1.55), ROSE, seg=14)
            capital(a, x, yy, 0.3, z0 + 2.62, z0 + 2.95)
    b = z0 + 2.95
    a.on().block(-1.5, 1.5, y + 0.25, y + 2.05, b, b + 0.2, WHITE, bevel=0.02)
    face(a, (0, y + 0.24), (0, -1), 2.7, b + 0.03, b + 0.17, GOLD, (0, 0, 2.7, 0.14))
    a.on().arcade(-1.45, 1.45, b + 0.2, b + 0.72, y + 0.42, 0.16, [(-1.12 + 0.28 * i, 0.1, b + 0.45) for i in range(9)], WHITE)
    a.prism([(-1.55, b + 0.72), (1.55, b + 0.72), (0, b + 1.55)], 1.7, WHITE, axis='y', at=(0, y + 1.15, 0))
    a.quad([(-1.1, y + 0.29, b + 0.8), (1.1, y + 0.29, b + 0.8), (0, y + 0.29, b + 1.4)], GOLD)
    for s in (-1, 1):
        a.block(*sorted((s * 1.42, s * 1.66)), y + 0.28, y + 0.54, b + 0.2, b + 1.35, WHITE, bevel=0.02)
    f = y + 0.62
    a.on().block(-0.86, 0.86, f, f + 0.12, z0, z0 + 1.95, GOLD, bevel=0.03)
    a.prism([(-0.86, z0 + 1.95)] + list(reversed(arc(0, 0.86, z0 + 1.95))) + [(0.86, z0 + 1.95)], 0.12, GOLD, axis='y', at=(0, f + 0.06, 0))
    face(a, (0, f - 0.012), (0, -1), 1.3, z0 + 0.15, z0 + 2.6, PAINT, (0.505, 0.505, 0.745, 0.995), arch=True)
    for s in (-1, 1):  # the glory of angels, gilded wood
        for i in range(4):
            a.on(s * (0.95 - 0.02 * i), f - 0.02, z0 + 0.15 + 0.52 * i)
            a.lathe([(0.15, 0), (0.12, 0.25), (0.07, 0.36), (0.09, 0.42), (0.0, 0.5)], (0, 0, 0), GOLD, seg=8)
    # the apse
    round_wall(a, 0, 37.6, 3.58, PRES, 5.7, GREY)
    round_wall(a, 0, 37.6, 3.55, 5.7, 6.35, GOLD)
    round_wall(a, 0, 37.6, 3.52, 6.35, 6.6, WHITE)
    for i in range(12):  # the lambs that walk to the middle
        u = math.pi * (0.06 + 0.88 * i / 11)
        a.on(3.52 * math.cos(u), 37.6 + 3.52 * math.sin(u), 5.86, math.degrees(u) - 90)
        s = 1 if i < 6 else -1
        a.block(-0.13, 0.13, -0.04, 0.01, 0.14, 0.27, WHITE, bevel=0.02).block(*sorted((s * 0.1, s * 0.2)), -0.05, 0.01, 0.23, 0.33, WHITE)
        for x in (-0.09, 0.07):
            a.block(x, x + 0.03, -0.03, 0.01, 0.02, 0.15, WHITE)
    conch(a, 0, 37.6, 3.56, 6.6, PAINT, (0.0, 0.12, 0.5, 0.92))
    for s in (-1, 1):  # the two small doors to the gallery behind
        a.on(s * 2.95, 39.5, 0, -s * 57)
        a.block(-0.55, 0.55, -0.06, 0.12, PRES, PRES + 2.3, GREEN).block(-0.42, 0.42, -0.1, 0.0, PRES, PRES + 2.15, 'M_Panel_Dark')
        solid(a, s * 3.55, s * 3.62, 33.7, 37.6, PRES, 6.6, GREY, hard=False)
    # chapels beside the choir
    for s in (-1, 1):
        x, y, r = s * SIDE[0], 36.0, 2.58
        round_wall(a, x, y, r, FLOOR, 2.6, ROSE if s < 0 else CREAM)
        round_wall(a, x, y, r, 2.6, 3.9, VAULT)
        conch(a, x, y, r, 3.9, VAULT)
        for q in (-1, 1):
            solid(a, x + q * 2.56, x + q * 2.62, 33.7, 36.0, FLOOR, 3.9, CREAM, hard=False)
            u = math.pi / 2 + q * 0.95
            face(a, (x + 2.5 * math.cos(u), y + 2.5 * math.sin(u)), (-math.cos(u), -math.sin(u)), 0.75, 1.9, 3.6, GLASS, arch=True)
    x = -SIDE[0]  # the Sacred Heart
    solid(a, x - 1.6, x + 1.6, 36.9, 38.0, FLOOR, FLOOR + 0.16, GREEN)
    solid(a, x - 1.05, x + 1.05, 37.25, 37.95, FLOOR + 0.16, FLOOR + 1.12, WHITE, bevel=0.03)
    a.on().block(x - 1.1, x + 1.1, 38.0, 38.15, FLOOR + 1.1, 3.4, GOLD)
    face(a, (x, 37.98), (0, -1), 1.9, FLOOR + 1.25, 3.9, PAINT, (0.755, 0.505, 0.995, 0.995), arch=True)
    x = SIDE[0]  # to the sacristy
    solid(a, x - 0.85, x + 0.85, 38.2, 38.5, FLOOR, 2.9, WHITE)
    a.on().block(x - 0.6, x + 0.6, 38.14, 38.2, FLOOR, 2.65, WALNUT)


def organ(a):
    """The Zanin organ of 1990: two tall cases with a slanting top, a low curved front between them, the console."""
    x0, yc = -11.95, 29.1
    n = 7

    def case(y0, y1, z0, z1, deep, count, high, low, dip=False):
        solid(a, x0, x0 + deep, y0, y1, z0, z1, 'M_Plywood_Orange', bevel=0.02)
        for i in range(count):
            t = (i + 0.5) / count
            y = y0 + 0.08 + (y1 - y0 - 0.16) * t
            k = abs(2 * t - 1)
            h = low + (high - low) * (k if dip else 1 - k)
            r = min(0.09, (y1 - y0 - 0.16) / count * 0.46)
            a.on().cyl(r, h, (x0 + deep + 0.07, y, z0 + 0.35 + h / 2), PIPE, seg=10)
            a.cyl(0.02, 0.3, (x0 + deep + 0.07, y, z0 + 0.2), PIPE, seg=8, r2=r)
        for yy in (y0, y1):
            a.on().block(x0, x0 + deep + 0.22, yy - 0.05, yy + 0.05, z0, z1, 'M_Plywood_Orange')
        a.on().block(x0, x0 + deep + 0.22, y0, y1, z0, z0 + 0.06, 'M_Plywood_Orange')
        for i in range(n):  # turned lattice above the pipes
            y = y0 + (y1 - y0) * (i + 0.5) / n
            a.on().block(x0 + deep, x0 + deep + 0.03, y - 0.02, y + 0.02, z1 - 0.7, z1, WALNUT)
        a.on().block(x0, x0 + deep + 0.24, y0 - 0.05, y1 + 0.05, z1, z1 + 0.1, 'M_Plywood_Orange')
    case(25.6, 27.5, 2.5, 6.4, 1.0, 11, 3.0, 1.5)
    case(30.7, 32.9, 2.5, 7.0, 1.0, 13, 3.6, 1.8)
    case(27.6, 30.6, 1.9, 4.1, 0.8, 21, 1.6, 0.85, dip=True)
    solid(a, x0, x0 + 1.1, 25.6, 32.9, FLOOR, 2.5, 'M_Plywood_Orange')
    for y in (25.9, 27.0, 31.0, 32.1):
        a.on().block(x0 + 1.1, x0 + 1.13, y, y + 0.8, FLOOR + 0.2, 2.1, WOOD, bevel=0.012)
    solid(a, x0 + 1.1, x0 + 1.9, yc - 0.85, yc + 0.85, FLOOR, 1.35, WOOD)
    for i in range(4):  # four keyboards
        a.on().block(x0 + 1.72 + 0.09 * i, x0 + 1.95 + 0.09 * i, yc - 0.55, yc + 0.55, 1.36 - 0.07 * i + 0.1, 1.4 - 0.07 * i + 0.1, WHITE)
    a.on().block(x0 + 1.2, x0 + 1.35, yc - 0.6, yc + 0.6, 1.35, 1.95, WOOD)
    solid(a, x0 + 2.5, x0 + 2.9, yc - 0.7, yc + 0.7, FLOOR, 0.95, WOOD)


def right_arm(a):
    """Altar of the Consolata: two mosaics, the window over it, the font of white marble in front."""
    x, y = 11.95, 29.1
    solid(a, x - 1.4, x, y - 1.8, y + 1.8, FLOOR, FLOOR + 0.16, GREEN)
    solid(a, x - 0.95, x - 0.2, y - 1.15, y + 1.15, FLOOR + 0.16, FLOOR + 1.12, ROSE, bevel=0.03)
    a.on().block(x - 0.2, x, y - 3.6, y + 3.6, FLOOR, 3.75, CREAM)
    for s, u in ((-1, 0.5), (1, 0.75)):
        face(a, (x - 0.22, y + s * 2.35), (-1, 0), 1.9, 1.75, 3.65, PAINT, (u, 0.0, u + 0.25, 0.5))
    a.on().block(x - 0.3, x - 0.2, y - 0.8, y + 0.8, FLOOR + 1.12, 3.65, GOLD)
    face(a, (x - 0.32, y), (-1, 0), 1.3, FLOOR + 1.25, 3.5, PAINT, (0.505, 0.505, 0.745, 0.995))
    a.on().lathe([(0.3, FLOOR), (0.24, FLOOR + 0.2), (0.26, FLOOR + 0.55), (0.62, FLOOR + 0.8), (0.72, FLOOR + 1.0), (0.66, FLOOR + 1.02), (0.5, FLOOR + 0.88), (0.0, FLOOR + 0.86)],
                 (x - 3.0, y, 0), WHITE, seg=22)
    a.collide((1.2, 1.2, 1.0), (x - 3.0, y, FLOOR + 0.5))
    for s in (-1, 1):  # great windows of the transept
        face(a, (s * 11.93, y), (-s, 0), 3.0, 4.3, 8.4, GLASS, (0, 0, 1, 1), arch=True)


def furniture(a):
    for s in (-1, 1):
        for i in range(13):  # pews
            y = 8.0 + 1.14 * i
            x0, x1 = s * 1.15, s * 4.5
            a.on()
            lo, hi = sorted((x0, x1))
            a.block(lo, hi, y, y + 0.36, FLOOR + 0.42, FLOOR + 0.46, WALNUT)
            a.block(lo, hi, y + 0.36, y + 0.4, FLOOR + 0.3, FLOOR + 0.92, WALNUT)
            a.block(lo, hi, y + 0.52, y + 0.7, FLOOR + 0.16, FLOOR + 0.2, WALNUT)
            a.block(lo, hi, y + 0.36, y + 0.55, FLOOR + 0.9, FLOOR + 0.94, WALNUT)
            for x in (lo, (lo + hi) / 2 - 0.03, hi - 0.06):
                a.block(x, x + 0.06, y - 0.02, y + 0.7, FLOOR, FLOOR + 0.12, WALNUT).block(x, x + 0.06, y + 0.02, y + 0.42, FLOOR + 0.1, FLOOR + (0.9 if x != lo and x != hi - 0.06 else 0.98), WALNUT)
            a.collide((hi - lo, 0.45, 0.95), ((lo + hi) / 2, y + 0.2, FLOOR + 0.475))
        for y in (5.8, 10.8, 15.8):  # confessionals: a door in the middle under a gable, a lower wing on each side
            w = 11.95
            solid(a, s * w, s * (w - 1.0), y - 0.62, y + 0.62, FLOOR, FLOOR + 2.3, WOOD)
            for q in (-1, 1):
                solid(a, s * w, s * (w - 0.85), *sorted((y + q * 0.62, y + q * 1.45)), FLOOR, FLOOR + 1.95, WOOD, bevel=0.02)
                a.on().block(*sorted((s * (w - 0.85), s * (w - 0.88))), *sorted((y + q * 0.74, y + q * 1.33)), FLOOR + 0.9, FLOOR + 1.7, WALNUT, bevel=0.012)
            a.on(s * (w - 0.5), y, 0, 90)
            a.prism([(-0.75, FLOOR + 2.3), (0.75, FLOOR + 2.3), (0, FLOOR + 2.95)], 1.05, WOOD, axis='y')
            a.on().block(*sorted((s * (w - 1.0), s * (w - 1.03))), y - 0.4, y + 0.4, FLOOR + 0.1, FLOOR + 1.9, WALNUT)
            a.block(*sorted((s * (w - 1.03), s * (w - 1.05))), y - 0.3, y + 0.3, FLOOR + 0.85, FLOOR + 1.75, 'M_Windscreen_Green')
        # the marble rail that once closed the choir, now by the entrance, open in the middle
        for i in range(5):
            x = s * (1.75 + 0.6 * i)
            a.on().block(*sorted((x, x + s * 0.5)), 6.85, 6.97, FLOOR + 0.12, FLOOR + 0.8, WHITE)
        solid(a, s * 1.55, s * 4.75, 6.78, 7.04, FLOOR + 0.78, FLOOR + 0.92, WHITE, bevel=0.03)
        solid(a, s * 1.55, s * 4.75, 6.78, 7.04, FLOOR, FLOOR + 0.12, GREEN)
        a.on().lathe([(0.16, FLOOR), (0.09, FLOOR + 0.2), (0.09, FLOOR + 0.7), (0.3, FLOOR + 0.92), (0.24, FLOOR + 0.94), (0, FLOOR + 0.86)], (s * 2.2, 5.9, 0), WHITE, seg=16)  # holy water
    # gallery with the pipes of the first organ over the entrance
    a.on()
    solid(a, -4.95, 4.95, 5.45, 6.6, 5.3, 5.55, WHITE, bevel=0.04)
    a.block(-4.95, 4.95, 6.45, 6.55, 5.55, 6.4, WHITE)
    for i in range(14):
        a.block(-4.7 + 0.68 * i, -4.25 + 0.68 * i, 6.55, 6.58, 5.68, 6.25, GOLD if i % 2 else ROSE)
    for i in range(35):
        x = -3.9 + 7.8 * i / 34
        h = 1.7 + 1.5 * abs(math.sin(i / 34 * math.pi * 3)) * (1 - 0.35 * abs(x) / 3.9)
        a.cyl(0.085, h, (x, 5.75, 5.75 + h / 2), PIPE, seg=8)
    a.block(-4.1, 4.1, 5.5, 5.62, 5.55, 7.0, WOOD)
    # the silver saint on her base, at the beginning of the left aisle
    solid(a, -9.6, -8.4, 3.35, 4.5, FLOOR, FLOOR + 0.75, GREEN, bevel=0.03)
    statue(a, -9.0, 3.95, FLOOR + 0.75, 2.5, PIPE, 180)
    for i in range(16):  # roses at her feet
        a.on().box((0.13, 0.13, 0.11), (-9.5 + 0.065 * i, 4.42 - 0.05 * (i % 3), FLOOR + 0.8 + 0.05 * (i % 2)), RED, bevel=0.03, rot=(20 * i, 13 * i, 31 * i))


def build():
    a = Church(NAME, 'Landmarks', 110000)
    LAMPS.clear()
    floor(a)
    walls(a)
    nave_vault(a)
    for s in (-1, 1):
        for y in (8.3, 13.3, 18.3):
            column(a, s * 5.55, y)
        pier(a, s * 5.55, 23.8, 1.25, 7.6, [(-s, 0), (0, -1)], 0 if s < 0 else 2)
        pier(a, s * 5.35, 25.05, 0.9, 7.6, [(-s, 0), (0, 1)], 1 if s < 0 else 3)
        pier(a, s * 5.0, 33.35, 1.0, 7.6, [(-s, 0), (0, -1), (s, 0)], 2 if s < 0 else 0)
        pier(a, s * 11.6, 24.3, 0.7, 5.6, [(-s, 0)], 1)
        for y in (6.95, 10.8, 15.8, 20.8):
            lamp(a, s * 5.55, y, 4.7, 7.2 if y > 7 else 6.5)
        lamp(a, s * 4.3, 31.0, 5.4, 11.8)
        LAMPS.append((s * 9.0, 11.0, 6.2, 45, 12))
        LAMPS.append((s * 9.0, 20.0, 6.2, 45, 12))
        LAMPS.append((s * 8.6, 28.6, 7.6, 80, 13))
        LAMPS.append((s * 8.6, 35.0, 4.6, 35, 7))
    LAMPS.extend([(0, 11.0, 7.6, 110, 15), (0, 19.0, 7.6, 110, 15), (0, 28.5, 10.5, 120, 14), (0, 34.6, 6.0, 90, 11), (0, 1.8, 4.2, 25, 6)])
    choir(a)
    organ(a)
    right_arm(a)
    furniture(a)
    a.on()
    return a


def ways():
    m = 0.36
    f = FLOOR
    return {
        'steps, door, middle of the nave, crossing': (m, 1.8, 0.12, [(0, -4.3), (0, -3), (0, 7), (0, 24), (0, 28.8)]),
        'up to the altar': (m, 1.8, f, [(0, 28), (-2.7, 28.6), (-2.7, 34.6), (-2.6, 37.2)]),
        'left aisle and the organ': (m, 1.8, f, [(0, 7.45), (-5.1, 7.45), (-7.6, 7.45), (-8.6, 9), (-8.6, 23), (-8.6, 27), (-3, 27.6)]),
        'right aisle and the font': (m, 1.8, f, [(0, 7.45), (5.1, 7.45), (7.6, 7.45), (8.6, 9), (8.6, 23), (8.0, 27), (3, 27.6)]),
        'chapel of the Sacred Heart': (m, 1.8, f, [(-8.0, 27), (-8.0, 33), (-8.6, 34), (-8.6, 36.3)]),
        'to the sacristy door': (m, 1.8, f, [(7.4, 27), (7.4, 32), (8.6, 34), (8.6, 37.4)]),
        'the silver statue': (m, 1.8, f, [(-7.6, 7.45), (-9.0, 7.0), (-9.0, 5.1)])}


def check(models):
    pala.ROUTES, pala.HX, pala.HY = ways(), 1e3, 1e3
    print('   ways closed:', pala.check_routes(models))


def placement():
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    old['landmarks'][NAME] = dict(at=list(C), front=list(FRONT))
    old['props'][NAME] = dict(lights=[[*(round(v, 2) for v in world(x, y)), round(z, 2), cd, reach] for x, y, z, cd, reach in LAMPS], instances={})
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Nave': ((0, 30, 4.6), (0, 7.6, 2.1), 17),
    'Altar': ((0, 37, 4.2), (0.4, 27.0, 2.0), 19),
    'Organ': ((-11, 27.5, 3.8), (3.2, 21.6, 2.1), 18),
    'Aisle': ((-8.8, 24, 3.6), (-8.4, 4.9, 2.1), 17),
    'Dome': ((0, 30.2, 13), (0.5, 25.5, 1.9), 15),
    'Entrance': ((0, 4, 4.4), (0.6, 24, 2.3), 19),
    'Door': ((0, 8, 2.6), (0, -9, 1.8), 24),
}


def pictures(wanted, draft):
    nt.studio((0, 20, 3), (0, 8, 2), 20, sun=(48, 0, 48), ground=False)
    lamps = []
    for x, y, z, cd, _r in LAMPS:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size, lit.color = cd * 2.2, 0.25, (1, 0.86, 0.66)
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)
        lamps.append(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not wanted or name in wanted:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A5_Santuario_{}.jpg'.format(name), (720, 480) if draft else (1200, 800), 12 if draft else 28)
