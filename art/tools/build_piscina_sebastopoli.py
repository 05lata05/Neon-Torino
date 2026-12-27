"""Piscina Sebastopoli, corso Sebastopoli 260 (A7): the municipal pool under the gym of the school, to walk through. From the repository root:
    blender --background --python art/tools/build_piscina_sebastopoli.py      (-- View [View]: only those pictures; -- none: only the files)

Real data (art/refs/Piscina_Sebastopoli/STUDY.md): outline and heights from OpenStreetMap and Arpa Piemonte (15 to 16 m), dark roof of two slopes
from the aerial photo; from photographs that were looked at and never copied: two pools side by side, ceiling of concrete beams, white
frames in tall windows on the trees, columns with dark blue tiles at the foot, floor of pale tiles, white grating, steel rails,
painted panels with swimmers under a band of windows, dark blue desk in the renewed office. The City names a gym in the same complex.
Invented: that the gym is above the pool (the only way to fill 16 m that fits the flat concrete ceiling), size and place of the pools, all walls,
stairs, rooms and furniture, the fronts and their windows, the drawing of the panels. The part that joins the school is a closed shell.

Frame: x to the right of who enters (east), y inwards (north), z = 0 the street; pivot on the front.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_art as nt  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from pool_parts import (BLUE, CONC, CREAM, DECK, PAINT, PLASTER, RED, ROOF, SKY, STEEL, TIMBER, WHITE, Place, place, run)  # noqa: E402

NAME = 'SM_Piscina_Sebastopoli'
FRAME = (-812.3, -204.55), (-0.438, 0.899)
ALONG = (FRAME[1][1], -FRAME[1][0])
F, F1, F2 = 0.15, 3.75, 7.35
NAVY, OUT, FLOOR = 'M_Tiles_Navy', 'M_Plaster_Cream', 'M_Tiles_Beige'
WX, EX, BX, D, BD = -20.0, 9.7, 22.0, 45.3, 24.8  # west wall, wall between hall and side block, east wall, depths
HY = 10.0  # wall between the foyer and the pool
CEIL, EAVE, RIDGE, RX = 6.5, 13.6, 16.0, -5.6
BIG, SMALL = (-16.0, -3.5, 15.5, 40.5), (0.4, 6.4, 22.0, 37.0)
STAIR = (-19.7, -15.5, 0.35, 5.4)


def world(x, y):
    (cx, cy), f = FRAME
    return cx + ALONG[0] * x - f[0] * y, cy + ALONG[1] * x - f[1] * y


def shell(a):
    """Outer walls of the three blocks, roofs."""
    band = dict(back=PLASTER)
    # front on the corso: hall block, then side block
    low = [(1.0, 5.0, 1.0, 2.9, 'dark'), (6.0, 11.0, 1.0, 2.9, 'dark'), (12.5, 17.5, F, 3.0, 'steel'), (18.5, 21.5, F, 2.6, 'open'),
           (22.5, 27.5, F, 3.0, 'steel'), (31.5, 35.5, 1.6, 2.9, 'dark'), (37, 41, 1.6, 2.9, 'dark')]
    mid = [(6.0 + 4.6 * k, 10.0 + 4.6 * k, 4.7, 6.6, 'steel') for k in range(5)] + [(31.5, 35.5, 4.7, 6.6, 'steel'), (37, 41, 4.7, 6.6, 'steel')]
    top = [(1.0, 5.0, 4.7, 10.6, 'steel')] + [(6.0 + 4.6 * k, 10.0 + 4.6 * k, 8.3, 10.2, 'steel') for k in range(5)] + [(31.5, 35.5, 8.3, 10.2, 'steel'), (37, 41, 8.3, 10.2, 'steel')]
    a.wall((WX, 0), (BX, 0), 0, EAVE, OUT, low + mid + top, **band)
    # west, on the trees: windows of the pool, of the gym
    west = [(D - y1, D - y0, 1.35, 5.8, 'steel') for y0, y1 in WINDOWS_W] + [(D - y1, D - y0, 10.2, 12.4, 'steel') for y0, y1 in WINDOWS_W]
    a.wall((WX, D), (WX, 0), 0, EAVE, OUT, west, **band)
    north = [(EX - x1, EX - x0, 1.35, 5.8, 'steel') for x0, x1 in WINDOWS_N] + [(EX - x1, EX - x0, 10.2, 12.4, 'steel') for x0, x1 in WINDOWS_N]
    a.wall((12.7, D), (WX, D), 0, EAVE, OUT, [(h[0] + 3.0, h[1] + 3.0, *h[2:]) for h in north], **band)
    a.wall((12.7, BD), (12.7, D), 0, EAVE, OUT, [(2.0, 3.4, F, 2.35, 'open')], **band)
    a.wall((BX, BD), (12.7, BD), 0, EAVE, OUT, [(1.2 + 0.0, 7.8, z, z + 1.9, 'steel') for z in (4.7, 8.3)], **band)
    a.wall((BX, 0), (BX, BD), 0, EAVE, OUT, [(1.0 + 3.6 * k, 3.6 + 3.6 * k, z, z + 1.9, 'steel') for k in range(3) for z in (4.7, 8.3)], **band)
    # the joint with the school, closed
    a.block(BX + 0.15, 37.0, 12.3, 24.8, 0, EAVE, OUT)
    for z in (1.6, 4.7, 8.3, 11.0):
        for y in (12.27, 24.83):
            a.box((11.0, 0.05, 1.6), (29.5, y, z + 0.8), 'M_Glass_Dark')
            for k in range(6):
                a.box((0.1, 0.08, 1.7), (24.0 + 2.2 * k, y, z + 0.8), STEEL)
    for z in (3.6, 7.2, EAVE - 0.2):  # bands of concrete between the floors
        a.box((BX - WX + 0.44, 0.1, 0.4), ((WX + BX) / 2, -0.17, z), CONC)
        a.box((0.1, D + 0.4, 0.4), (WX - 0.17, D / 2, z), CONC).box((12.7 - WX + 0.4, 0.1, 0.4), ((WX + 12.7) / 2, D + 0.17, z), CONC)
        a.box((0.1, 12.3, 0.4), (BX + 0.17, 6.15, z), CONC)
        a.box((0.1, D - BD, 0.4), (12.87, (D + BD) / 2, z), CONC)
    # roofs
    e, x0, x1 = 0.5, WX - 0.6, 12.7
    for xa, za, xb, zb, s in ((x0, EAVE, RX, RIDGE, 1), (x1 + 0.5, EAVE + 0.1, RX, RIDGE, -1)):
        a.quad([(xa, -e, za + 0.2), (xb, -e, zb), (xb, D + e, zb), (xa, D + e, za + 0.2)][::-s], ROOF)
        a.quad([(xa, -e, za - 0.05), (xb, -e, zb - 0.25), (xb, D + e, zb - 0.25), (xa, D + e, za - 0.05)][::s], 'M_Metal_Grey')
        for y in (-e, D + e):
            a.quad([(xa, y, za - 0.05), (xb, y, zb - 0.25), (xb, y, zb), (xa, y, za + 0.2)], 'M_Metal_Black', both=True)
        a.box((0.12, D + 2 * e, 0.3), (xa, D / 2, za + 0.06), 'M_Metal_Black')
    for y in (0.0, D):
        a.prism([(WX, EAVE), (12.7, EAVE), (RX, RIDGE - 0.2)], 0.3, OUT, axis='y', at=(0, y, 0))
    a.collide((x1 - x0, D, 0.3), ((x0 + x1) / 2, D / 2, EAVE + 0.4))
    # hipped roof of the side block, flat roof of the joint
    p, q, y0, y1, m = 12.9, BX + 0.5, -e, BD + e, (12.9 + BX + 0.5) / 2
    top = [(m, y0 + 4.5, 15.4), (m, y1 - 4.5, 15.4)]
    z = EAVE + 0.15
    for f in ([(p, y0, z), (q, y0, z), top[0]], [(q, y0, z), (q, y1, z), top[1], top[0]], [(q, y1, z), (p, y1, z), top[1]], [(p, y1, z), (p, y0, z), top[0], top[1]]):
        a.quad(f, ROOF)
    a.block(EX, BX + 0.4, y0, y1, EAVE - 0.05, z, PLASTER)
    a.box((15.4, 13.1, 0.12), (29.6, 18.55, EAVE + 0.06), ROOF)


def bays(p, q, n, gap=0.5):
    w = (q - p) / n
    return [(p + w * k + gap / 2, p + w * (k + 1) - gap / 2) for k in range(n)]


WINDOWS_W = bays(10.6, 45.0, 8)
WINDOWS_N = bays(-19.7, 9.4, 7)


def pool_hall(a):
    a.floor(WX + 0.1, -1.613, HY, D - 0.1, F, FLOOR, [BIG])
    a.floor(-1.613, EX, HY, D - 0.1, F, FLOOR, [SMALL])
    a.basin(*BIG, F, lanes=6, axis='y', blocks=1, corner=(0, 0), edge=PAINT, body=PAINT, top=SKY)
    a.basin(*SMALL, F, depth=0.9, corner=(1, 0), edge=PAINT)
    for y in (21, 35):
        a.ladder(BIG[0], y, F, (1, 0))
        a.ladder(BIG[1], y, F, (-1, 0))
    # ceiling: slab with beams of concrete
    a.block(WX + 0.1, EX, HY - 0.1, D - 0.1, F2 - 0.3, F2, CONC)
    n = 21
    for k in range(n):
        y = HY + 0.9 + (D - HY - 1.8) * k / (n - 1)
        a.box((EX - WX - 0.3, 0.34, F2 - 0.3 - CEIL), ((EX + WX) / 2, y, (F2 - 0.3 + CEIL) / 2), CONC)
    # columns with blue tiles at the foot
    for wins, along in ((WINDOWS_W, 'y'), (WINDOWS_N, 'x')):
        for (p, q), (r, s) in zip(wins, wins[1:]):
            c = (q + r) / 2
            x, y = (WX + 0.4, c) if along == 'y' else (c, D - 0.4)
            a.box((0.5, 0.5, CEIL - 1.4), (x, y, (CEIL + 1.4) / 2), PAINT).box((0.52, 0.52, 1.35), (x, y, F + 0.6), NAVY)
            a.collide((0.5, 0.5, CEIL), (x, y, CEIL / 2))
    for p, size in (((WX + 0.17, (HY + D) / 2, F + 0.55), (0.04, D - HY - 0.3, 1.1)), (((WX + EX) / 2, D - 0.17, F + 0.55), (EX - WX - 0.4, 0.04, 1.1))):
        a.box(size, p, 'M_Panel_Dark')
    # end wall: painted panels, band of windows of the gallery
    a.wall((WX, HY), (EX, HY), 0, F2, WHITE, [(20.0, 21.8, F, F + 2.2, 'open'), (0.6, 29.0, F1 + 0.95, F1 + 2.6, 'steel')], back=WHITE)
    for k in range(9):
        x = -18.4 + 3.1 * k
        if abs(x + 1.0) < 2.0 or k == 0:
            continue
        a.box((2.7, 0.05, 1.7), (x, HY + 0.19, F + 1.9), (SKY, 'M_Paint_Teal', BLUE)[k % 3])
        y = HY + 0.222
        for i in range(12):  # waves, a swimmer: head, body, arm
            x0, x1 = x - 1.35 + 0.225 * i, x - 1.35 + 0.225 * (i + 1)
            z0, z1 = (F + 1.5 + 0.12 * math.sin(v * 4 + k) for v in (x0, x1))
            a.quad([(x0, y, F + 1.05), (x0, y, z0), (x1, y, z1), (x1, y, F + 1.05)], ('M_Water_Deep', BLUE, SKY)[k % 3], both=True)
        body = [(-0.8, 1.75), (-0.2, 1.62), (0.35, 1.75), (0.35, 1.98), (-0.2, 1.9)]
        arm = [(0.2, 1.95), (0.55, 2.4), (0.95, 2.05), (0.85, 1.98), (0.55, 2.25), (0.34, 1.9)]
        for poly in (body, arm[:3] + arm[-2:]):
            a.quad([(x + s, y + 0.01, F + z) for s, z in poly], ('M_Plywood_Orange', 'M_Cloth_Beige')[k % 2], both=True)
        a.cyl(0.13, 0.03, (x + 0.5, y + 0.02, F + 1.95), (RED, 'M_GTT_Yellow')[k % 2], axis='y', seg=10)
    a.wall((EX, HY), (EX, D), 0, F2, WHITE, [(11.8, 13.4, F, F + 2.2, 'open'), (18.6, 20.0, F, F + 2.2, 'open')], back=WHITE, low=(F + 1.4, NAVY))
    for x in (-18, -9.8, -1.6, 7.6):
        for y in (14, 24, 34, 42):
            a.box((0.35, 0.7, 0.16), (x, y, CEIL - 0.12), 'M_Metal_Black').box((0.27, 0.6, 0.03), (x, y, CEIL - 0.21), 'M_Light_White')
            if (y in (14, 34)) == (x in (-18, -1.6)):
                a.lamp(x, y, CEIL - 0.25, 75, 17, False)
    for y in (19, 27, 35):
        a.bench(8.9, 9.4, y - 0.2 - 1.0 if y != 27 else 25.0, y + 0.8 if y != 27 else 27.0, F)
    for k in range(5):  # reels and floats on the north side
        a.box((0.9, 0.08, 1.4), (1.6 + 1.05 * k, D - 0.95, F + 0.72), ('M_Paint_Red', 'M_GTT_Yellow', 'M_Paint_Green', BLUE, SKY)[k], rot=(-10, 0, 0))
    a.block(-15.5, -13.2, 43.6, 44.3, F, F + 1.0, BLUE)


def fronts(a):
    """Foyer on the ground floor, gallery over it, stairs, changing rooms of the gym on the second floor."""
    x0, x1, y0, y1 = STAIR
    a.floor(WX + 0.1, EX, 0.1, HY, F, FLOOR)
    for z in (F1, F2):
        a.floor(WX + 0.1, EX, 0.1, HY - (0.1 if z == F2 else 0), z, 'M_Floor_Resin' if z == F2 else FLOOR, [STAIR])
        a.rail((x1 + 0.03, y0), (x1 + 0.03, y1 + 0.05), z)
        if z == F2:
            a.rail((x0, y1 + 0.03), (-17.7, y1 + 0.03), z)
    xm = (x0 + x1) / 2
    for z0, z1 in ((F, F1), (F1, F2)):
        h = (z0 + z1) / 2
        a.flight(x0, xm - 0.05, y1, y0 + 1.6, z0, h, 11, 'y', 'M_Luserna_Stone')
        a.block(x0, x1, y0, y0 + 1.6, h - 0.2, h, 'M_Luserna_Stone')
        a.flight(xm + 0.05, x1, y0 + 1.6, y1, h, z1, 11, 'y', 'M_Luserna_Stone')
        a.tube([(xm, y1, z0 + 1.0), (xm, y0 + 1.6, h + 1.0), (xm, y1, z1 + 1.0)], 0.03, STEEL, seg=6)
    # entrance
    text(a, 'PISCINA SEBASTOPOLI', 0.62, (0, -1.46, 3.5), (0, -1, 0), PAINT)
    a.box((11.0, 0.1, 0.9), (0, -1.4, 3.5), 'M_Cloth_Navy').box((11.0, 1.3, 0.14), (0, -0.78, 3.05), STEEL)
    a.block(-4.0, 4.0, -2.0, -0.14, -0.1, 0.08, 'M_Luserna_Stone')
    # foyer: dark blue desk, timber tables
    a.block(3.6, 8.2, 5.2, 5.9, F, F + 1.0, 'M_Cloth_Navy')
    a.box((4.8, 0.85, 0.06), (5.9, 5.55, F + 1.05), TIMBER)
    for x in (5.0, 6.8):
        a.box((0.5, 0.04, 0.32), (x, 5.6, F + 1.33), 'M_Paint_Black')
    a.box((5.0, 0.05, 2.0), (6.2, HY - 0.19, F + 1.6), TIMBER)
    text(a, 'PISCINA', 0.5, (6.2, HY - 0.23, F + 1.8), (0, -1, 0), PAINT)
    for x in (-12.5, -8.5):
        a.box((1.8, 0.8, 0.05), (x, 2.2, F + 0.73), TIMBER)
        for s in (-0.8, 0.8):
            a.box((0.05, 0.7, 0.7), (x + s, 2.2, F + 0.35), STEEL)
        a.collide((1.8, 0.8, 0.75), (x, 2.2, F + 0.37))
        a.bench(x - 0.8, x + 0.8, 1.2, 1.5, F)
    a.block(-15.2, -14.4, 8.8, 9.8, F, F + 1.9, RED)
    for x in (-0.9 - 1.1, 1.1 + 0.3):
        a.block(x - 0.06, x + 0.06, 7.2, 8.2, F, F + 1.0, STEEL)
    # gallery: steps with benches behind the windows
    for k in range(2):
        a.bench(-14, 3.0, 8.3 - 1.5 * k, 8.65 - 1.5 * k, F1)
    a.block(5.6, 8.8, 1.4, 2.1, F1, F1 + 1.05, 'M_Cloth_Navy')
    a.box((3.4, 0.85, 0.05), (7.2, 1.75, F1 + 1.08), TIMBER)
    # second floor: two changing rooms, door of the gym
    a.wall((WX, HY), (EX, HY), F2, EAVE, PLASTER, [(17.0, 19.0, F2, F2 + 2.2, 'open')], back=PLASTER)
    for s0, s1, name in ((-14.6, -8.0, 'SPOGLIATOIO A'), (2.6, 9.55, 'SPOGLIATOIO B')):
        a.wall((s0, 5.6), (s1, 5.6), F2, F2 + 3.0, PLASTER, [(2.4, 3.6, F2, F2 + 2.1, 'open')], t=0.12)
        a.wall((s0, 5.6), (s0, HY), F2, F2 + 3.0, PLASTER, t=0.12)
        if s1 < 9:
            a.wall((s1, 5.6), (s1, HY), F2, F2 + 3.0, PLASTER, t=0.12)
        a.block(s0, s1, 5.6, HY - 0.15, F2 + 3.0, F2 + 3.08, PLASTER)
        a.bench(s0 + 0.4, s0 + 0.8, 6.2, 9.6, F2)
        a.bench(s1 - 0.8, s1 - 0.4, 6.2, 9.6, F2)
        text(a, name, 0.2, ((s0 + s1) / 2 - 0.3, 5.53, F2 + 2.45), (0, -1, 0), BLUE)
        a.lamp((s0 + s1) / 2, 7.8, F2 + 3.0, 14, 6)
    for z in (F1, F2):
        for x in (-11, -3.5, 5):
            a.lamp(x, 4 if z == F1 else 3.4, z - 0.2, 24, 9)
    for x in (-10, 4):
        a.lamp(x, 2.8, F2 + 3.8, 24, 10, False)
        a.box((1.2, 0.3, 0.06), (x, 2.8, F2 + 3.8), 'M_Light_White')
        a.tube([(x, 2.8, F2 + 3.8), (x, 2.8, EAVE)], 0.01, STEEL, seg=4)


def gym(a):
    """Second floor over the pool: court with lines, baskets, wall bars, timber beams of the roof."""
    x0, x1, y0, y1, z = WX + 0.15, EX - 0.15, HY + 0.15, D - 0.15, F2
    a.quad([(x0, y0, z + 0.01), (x1, y0, z + 0.01), (x1, y1, z + 0.01), (x0, y1, z + 0.01)], 'M_Floor_Beech')
    a.wall((EX, HY), (EX, D), F2, EAVE, PLASTER, [(0.8, 2.2, F2, F2 + 2.2, 'open')], back=PLASTER)
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, 7.5, 14.0

    def line(p, q, m=PAINT, w=0.05):
        a.box((abs(q[0] - p[0]) + w, abs(q[1] - p[1]) + w, 0.006), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 0.016), m)
    for s in (-1, 1):
        line((cx + s * hx, cy - hy), (cx + s * hx, cy + hy))
        line((cx - hx, cy + s * hy), (cx + hx, cy + s * hy))
        line((cx + s * 2.45, cy + s * hy), (cx + s * 2.45, cy + s * (hy - 5.8)))
        line((cx - s * 2.45, cy + s * hy), (cx - s * 2.45, cy + s * (hy - 5.8)))
        line((cx - 2.45, cy + s * (hy - 5.8)), (cx + 2.45, cy + s * (hy - 5.8)))
        line((cx - 4.5, cy + s * 9), (cx + 4.5, cy + s * 9), 'M_GTT_Yellow')
        line((cx + s * 4.5, cy - 9), (cx + s * 4.5, cy + 9), 'M_GTT_Yellow')
        y = cy + s * (hy - 1.2)  # basket
        a.box((1.8, 0.04, 1.05), (cx, y, z + 3.43), PAINT).box((0.62, 0.05, 0.48), (cx, y, z + 3.3), RED).box((0.52, 0.06, 0.38), (cx, y, z + 3.3), PAINT)
        a.tube([(cx + 0.225 * math.cos(t * math.pi / 4), y - s * 0.32 + 0.225 * math.sin(t * math.pi / 4), z + 3.05) for t in range(8)], 0.012, 'M_Paint_Red', seg=5, closed=True)
        for t in range(8):
            c, n = math.cos(t * math.pi / 4), math.sin(t * math.pi / 4)
            a.tube([(cx + 0.22 * c, y - s * 0.32 + 0.22 * n, z + 3.05), (cx + 0.14 * c, y - s * 0.32 + 0.14 * n, z + 2.65)], 0.005, PAINT, seg=3)
        for k in (-0.6, 0.6):
            a.tube([(cx + k, y, z + 3.4), (cx + k, cy + s * (hy + 2.9), z + 3.6)], 0.04, STEEL, seg=6)
    line((cx - hx, cy), (cx + hx, cy))
    ring = [(cx + 1.8 * math.cos(t * math.pi / 12), cy + 1.8 * math.sin(t * math.pi / 12)) for t in range(25)]
    for p, q in zip(ring, ring[1:]):
        k = 1.76 / 1.8
        a.quad([(p[0], p[1], z + 0.018), (q[0], q[1], z + 0.018), (cx + (q[0] - cx) * k, cy + (q[1] - cy) * k, z + 0.018), (cx + (p[0] - cx) * k, cy + (p[1] - cy) * k, z + 0.018)][::-1], PAINT)
    for k in range(6):  # wall bars
        y = 15 + 1.0 * k
        a.box((0.12, 0.06, 2.6), (x1 - 0.07, y - 0.5, z + 1.3), TIMBER)
        for i in range(12):
            a.cyl(0.018, 0.96, (x1 - 0.12, y, z + 0.25 + 0.2 * i), TIMBER, axis='y', seg=6)
    a.box((0.12, 0.06, 2.6), (x1 - 0.07, 20.5, z + 1.3), TIMBER)
    a.collide((0.2, 6, 2.6), (x1 - 0.1, 17.5, z + 1.3))
    for y in (28, 33, 38):
        a.bench(x0 + 0.3, x0 + 0.65, y - 1.5, y + 1.5, F2)
    for k in range(8):  # beams under the two slopes
        y = 12 + 4.6 * k
        a.beam((WX + 0.1, y, EAVE - 0.05), (RX, y, RIDGE - 0.3), 0.22, 0.8)
        a.beam((12.6, y, EAVE - 0.05), (RX, y, RIDGE - 0.3), 0.22, 0.8)
        if k % 2:
            for x in (-13, 2):
                a.box((0.6, 0.6, 0.12), (x, y, 13.2), 'M_Light_White')
                a.tube([(x, y, 13.2), (x, y, 14.4)], 0.01, STEEL, seg=4)
                a.lamp(x, y, 13.1, 85, 17, False)


def side(a):
    """Side block: changing rooms on the ground floor, fitness and spa on the first, a room for courses on the second; stores behind."""
    x0, x1 = EX + 0.15, BX - 0.15
    a.floor(EX, x1, 0.1, BD - 0.1, F, DECK)
    a.floor(EX, 12.6, BD - 0.1, D - 0.1, F, DECK)
    # ground floor
    a.wall((EX, 0), (EX, HY), 0, F2, PLASTER, [(0.6, 2.2, F, F + 2.2, 'open'), (6.0, 7.6, F1, F1 + 2.2, 'open')], back=PLASTER)
    a.wall((EX, 2.5), (BX, 2.5), F, F1 - 0.2, PLASTER, [(3.6, 5.0, F, F + 2.15, 'open'), (9.0, 10.4, F, F + 2.15, 'open')], t=0.15)
    a.wall((15.85, 2.5), (15.85, 21.2), F, F1 - 0.2, WHITE, t=0.2)
    a.wall((EX, 21.2), (BX, 21.2), F, F1 - 0.2, WHITE, [(2.4, 3.8, F, F + 2.15, 'open'), (8.6, 10.0, F, F + 2.15, 'open')], t=0.15)
    for p, q, name, door in ((x0, 15.75, 'UOMINI', 14.0), (15.95, x1, 'DONNE', 19.4)):
        text(a, name, 0.24, (door, 2.41, F + 2.4), (0, -1, 0), BLUE)
        a.lockers(p, p + 0.5, 3.4, 15.4, F, 'x+')
        a.lockers(q - 0.5, q, 3.4, 15.4, F, 'x-')
        m = (p + q) / 2
        for y in (6.2, 11.4):
            a.bench(m - 0.2, m + 0.2, y - 1.4, y + 1.4, F)
        a.wall((p - 0.1, 16.0), (q + 0.1, 16.0), F, F1 - 0.2, WHITE, [(2.2, 3.7, F, F + 2.15, 'open')], t=0.12)
        for x, s in ((p, 1), (q, -1)):  # showers on both side walls
            for k in range(4):
                y = 16.9 + 1.05 * k
                a.tube([(x + s * 0.03, y, F + 1.1), (x + s * 0.03, y, F + 2.1), (x + s * 0.28, y, F + 2.12)], 0.014, STEEL, seg=5)
                a.cyl(0.07, 0.03, (x + s * 0.28, y, F + 2.08), STEEL, seg=8)
                a.box((0.06, 0.14, 0.2), (x + s * 0.04, y, F + 1.1), STEEL)
        for y in (6, 12, 18.6):
            a.lamp(m, y, F1 - 0.2, 20, 8)
    a.lamp(15.8, 1.3, F1 - 0.2, 16, 7)
    a.lamp(15.8, 23, F1 - 0.2, 18, 8)
    # stores along the pool
    for k in range(4):
        a.block(11.7, 12.4, 31.5 + 3.2 * k, 33.5 + 3.2 * k, F, F + 1.8, TIMBER)
    a.block(EX, 12.8, BD - 0.1, D - 0.1, F1 - 0.2, F1, PLASTER)
    a.lamp(11.2, 30, F1 - 0.2, 16, 8)
    a.lamp(11.2, 40, F1 - 0.2, 16, 8)
    # first floor: fitness, spa behind it
    a.floor(EX, x1, 0.1, BD - 0.1, F1, 'M_Rubber_Play')
    a.wall((EX, 15.0), (BX, 15.0), F1, F2 - 0.2, WHITE, [(3.0, 4.4, F1, F1 + 2.15, 'open')], t=0.15)
    a.wall((EX, HY), (EX, BD), F1, F2 - 0.2, PLASTER, t=0.1)
    for k in range(4):  # treadmills
        x = 12.6 + 2.2 * k
        a.block(x - 0.4, x + 0.4, 1.2, 3.0, F1, F1 + 0.18, 'M_Rubber_Black')
        for s in (-0.38, 0.38):
            a.tube([(x + s, 2.6, F1 + 0.15), (x + s, 1.3, F1 + 1.15), (x + s, 2.0, F1 + 1.1)], 0.025, STEEL, seg=6)
        a.box((0.7, 0.06, 0.35), (x, 1.3, F1 + 1.3), 'M_Paint_Black', rot=(20, 0, 0))
        a.collide((0.9, 0.3, 1.3), (x, 1.35, F1 + 0.65))
    for k in range(3):
        y = 7.5 + 2.4 * k
        a.block(20.4, 21.6, y - 0.25, y + 0.25, F1 + 0.35, F1 + 0.5, 'M_Paint_Black')
        a.box((0.5, 0.1, 0.35), (21.0, y, F1 + 0.18), STEEL)
        a.cyl(0.015, 1.9, (21.5, y, F1 + 1.1), STEEL, axis='y', seg=6)
        for s in (-0.8, 0.8):
            a.cyl(0.2, 0.09, (21.5, y + s, F1 + 1.1), 'M_Rubber_Black', axis='y', seg=12)
    a.box((x1 - x0, 9.5, 0.02), ((x0 + x1) / 2, 19.9, F1 + 0.01), CREAM)
    a.block(17.6, 21.7, 16.0, 19.8, F1, F1 + 0.75, SKY)  # whirlpool with its step
    a.quad([(18.0, 16.4, F1 + 0.76), (21.3, 16.4, F1 + 0.76), (21.3, 19.4, F1 + 0.76), (18.0, 19.4, F1 + 0.76)], 'M_Water_Pool')
    a.block(16.9, 17.6, 17.0, 18.8, F1, F1 + 0.35, PAINT)
    a.wall((17.6, 20.8), (BX, 20.8), F1, F2 - 0.2, TIMBER, [(0.6, 1.7, F1, F1 + 2.0, 'open')], t=0.12)
    a.wall((17.6, 20.8), (17.6, BD), F1, F2 - 0.2, TIMBER, t=0.12)
    a.block(20.9, 21.8, 21.0, 24.6, F1, F1 + 0.45, TIMBER)
    for k in range(3):
        a.box((0.65, 1.8, 0.08), (10.7 + 1.5 * k, 23.3, F1 + 0.4), PAINT, rot=(-8, 0, 0))
        a.collide((0.65, 1.8, 0.45), (10.7 + 1.5 * k, 23.3, F1 + 0.22))
    for x, y in ((13, 5), (19, 5), (16, 11), (12.5, 19.5), (19.6, 18), (19.5, 22.8)):
        a.lamp(x, y, F2 - 0.2, 20, 8)
    # second floor: courses, with mats
    a.floor(EX, x1, 0.1, BD - 0.1, F2, 'M_Wood_Bench')
    a.wall((EX, 0), (EX, HY), F2, EAVE, PLASTER, back=PLASTER)
    for i in range(3):
        for k in range(4):
            a.box((0.65, 1.8, 0.02), (13.4 + 2.4 * i, 5 + 4.2 * k, F2 + 0.02), (BLUE, 'M_Paint_Teal', RED)[(i + k) % 3])
    for y in (5, 12, 19):
        a.lamp(15.8, y, EAVE - 0.1, 45, 13)


def outside(a):
    """Benches and bicycle racks in front."""
    for x in (-9, 9):
        a.bench(x - 1, x + 1, -1.0, -0.55, 0)
    for k in range(6):
        x = 13.0 + 0.8 * k
        a.tube([(x, -1.3, 0), (x, -1.3, 0.75), (x, -0.5, 0.75), (x, -0.5, 0)], 0.022, STEEL, seg=6)
    a.collide((4.4, 0.9, 0.8), (15, -0.9, 0.4))


def build():
    a = Place(NAME, 'Landmarks', 90000)
    shell(a)
    pool_hall(a)
    fronts(a)
    gym(a)
    side(a)
    outside(a)
    return a


def ways():
    r, tall = 0.3, 1.8
    return {
        'street, foyer, pool': (r, tall, 0.0, [(0, -3.4), (0, 1), (0, 5), (0.6, 8), (0.9, 11.5), (0.9, 12.6)]),
        'men': (r, tall, F, [(0, 1.4), (11, 1.4), (14, 1.4), (14, 3.4), (14.1, 8.8), (14.1, 14), (12.8, 15), (12.8, 17), (12.8, 23), (8.6, 22.6)]),
        'women': (r, tall, F, [(14, 1.4), (19.4, 1.4), (19.4, 3.2), (20.1, 8.8), (20.1, 14), (18.6, 15), (18.6, 20), (18.9, 22.6), (12.8, 23)]),
        'round the big pool': (r, tall, F, [(0.9, 12.6), (-18.0, 13.0), (-18.0, 42.7), (-1.2, 42.7), (-1.2, 12.6)]),
        'round the small pool': (r, tall, F, [(-1.2, 20.2), (7.9, 20.2), (7.9, 39), (-1.2, 39)]),
        'out of the big pool': (r, tall, F - 1.13, [(-10, 30), (-12, 16.6), (-15.5, 16.6), (-17.2, 16.6)]),
        'out of the small pool': (r, tall, F - 0.98, [(3, 32), (3, 23.1), (6, 23.1), (7.9, 23.1)]),
        'stores, back door': (r, tall, F, [(7.9, 29.3), (10.7, 29.3), (10.7, 44), (10.7, 27.5), (14.0, 27.5)]),
        'stairs, gallery, second floor, gym': (r, tall, F, [(0, 5), (-14.6, 6.6), (-18.7, 6.6), (-18.7, 1.1), (-16.5, 1.1), (-16.5, 6.4), (-18.7, 6.4), (-18.7, 1.1), (-16.5, 1.1), (-16.5, 6.6), (-15.1, 6.8), (-15.1, 4.4), (-9, 4.4), (-2, 6), (-2, 12), (-5, 27), (8, 42), (-18, 42), (-18, 12)]),
        'gallery, fitness, spa': (r, tall, F1, [(-14.8, 6.2), (4, 6.2), (6, 6.8), (11, 6.8), (13.4, 6.8), (13.4, 16.5), (16.6, 20.0), (18.8, 20.3), (18.8, 22.6)]),
        'changing rooms of the gym': (r, tall, F2, [(-2, 4), (-11.6, 4.4), (-11.6, 8), (-11.6, 4.4), (5.6, 4.4), (5.6, 8)]),
        'courses': (r, tall, F2, [(-2, 12), (8.4, 11.5), (11, 11.5), (18, 11.5), (18, 3), (18, 23)]),
    }


VIEWS = {  # target, eye, lens
    'Front': ((0, 0, 6), (6, -30, 1.8), 20),
    'Back': ((-10, 30, 6), (-46, 66, 9), 24),
    'Pool': ((-12, 36, 2.4), (5, 11.6, 2.0), 15),
    'Pool_End': ((-8, 10, 2.8), (-2, 43.6, 2.0), 18),
    'Foyer': ((4, 6, 1.4), (-9, 5.4, 1.9), 17),
    'Gallery': ((-6, 20, 0), (-8, 6.0, 5.6), 17),
    'Gym': ((-5, 30, 9), (6, 11.4, 9.2), 15),
    'Changing': ((13, 15, 1.2), (14.6, 3.2, 1.9), 17),
    'Spa': ((19, 19, 4.6), (11, 15.6, 5.6), 17),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    a = build()
    ring = [(BIG[0], BIG[2]), (SMALL[1], BIG[2]), (SMALL[1], BIG[3]), (BIG[0], BIG[3])]
    outline = [(-20.4, -0.4), (22.4, -0.4), (22.4, 12.0), (37.2, 12.0), (37.2, 25.1), (13.1, 25.1), (13.1, 45.7), (-20.4, 45.7)]
    run(args, a, ways(), [(-60, 60, -40, 0), (12.5, 60, 25, 60)], VIEWS, 'Piscina_Sebastopoli',
        lambda: place(NAME, FRAME, world, 'Piscina_Sebastopoli', ['piscinaSebastopoli'], ring, outline, a.lamps, [((0, -6), 5.0)]))


if __name__ == '__main__':
    main()
