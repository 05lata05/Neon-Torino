"""What people carry, push and ride, and what the calendar puts in the streets (A6): bag, backpack, shopping, umbrella, phone, dog, pram,
bicycle, football, market stall, Christmas lights.

    blender --background --python art/tools/build_street_life.py            (`-- none`: only the files; `-- draft`: small pictures)

Contract: front = Blender's -Y (Unreal +X). What is held has its pivot in the hand and hangs down (-Z), the umbrella stands up from it;
the backpack has its pivot between the shoulders; dog, pram, bicycle, stall stand on the ground. SM_Life_Dog has no legs: four
SM_Life_Dog_Leg hang from (+-0.07, -0.20 / +0.19, 0.30); SM_Life_Bicycle no wheels: two SM_Life_Wheel, pivot on the axle, at y -0.53
and +0.50, z 0.34. SM_Life_Pram is pushed from behind: its handle is at (0, 0.45, 1.02). SM_Life_Lights hangs between two houses 14 m
apart, pivot in the middle at the height of its ends.

Invented details: everything; common shapes and sizes, no brands. The lights are a plain arch of lamps with a star, not the ones of the
city's "Luci d'Artista", which are works of their authors.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

BLACK, STEEL, BROWN, RED, WHITE = 'M_Metal_Black', 'M_Metal_Grey', 'M_Leather_Brown', 'M_Paint_Red', 'M_Paint_White'


def make(name, budget=4000):
    return Asset('SM_Life_' + name, 'Life', budget, collision=False)


def ball(a, c, r, mat, squash=(1, 1, 1), seg=12, rings=7):
    rows = []
    for k in range(rings):
        t = -math.pi / 2 + math.pi * k / (rings - 1)
        q = max(0.02, math.cos(t))
        rows.append([(c[0] + r * squash[0] * q * math.cos(2 * math.pi * i / seg), c[1] + r * squash[1] * q * math.sin(2 * math.pi * i / seg),
                      c[2] + r * squash[2] * math.sin(t)) for i in range(seg)])
    a.grid(rows, mat, close_u=True)


def briefcase():
    a = make('Briefcase')
    a.box((0.10, 0.40, 0.28), (0, 0, -0.20), BROWN, bevel=0.02, seg=2)
    a.tube([(0, -0.07, -0.06), (0, -0.06, -0.01), (0, 0.06, -0.01), (0, 0.07, -0.06)], 0.010, BROWN, seg=6)
    a.box((0.105, 0.05, 0.05), (0, 0, -0.14), STEEL, bevel=0.005)
    return a


def backpack():
    a = make('Backpack')
    a.box((0.28, 0.16, 0.42), (0, 0.17, -0.20), 'M_Cloth_Navy', bevel=0.05, seg=3)
    a.box((0.22, 0.06, 0.20), (0, 0.265, -0.28), 'M_Cloth_Red', bevel=0.025, seg=2)
    for x in (-0.11, 0.11):
        a.tube([(x, 0.09, 0.0), (x, 0.0, 0.075), (x, -0.105, 0.0), (x * 1.1, -0.115, -0.16), (x * 1.2, 0.08, -0.34)], 0.014, 'M_Cloth_Navy', seg=6)
    return a


def shopping():
    a = make('Shopping')
    rows = []
    for z, w, d in ((-0.50, 0.12, 0.07), (-0.46, 0.15, 0.09), (-0.30, 0.145, 0.085), (-0.18, 0.10, 0.045)):
        rows.append([(d * sx, w * sy, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    a.grid(rows, 'M_Cloth_White', close_u=True)
    a.quad([(-0.07, 0.12, -0.50), (0.07, 0.12, -0.50), (0.07, -0.12, -0.50), (-0.07, -0.12, -0.50)], 'M_Cloth_White')
    for y in (-0.05, 0.05):
        a.tube([(0, y * 1.4, -0.19), (0, y * 0.4, -0.01), (0, 0, 0.0)], 0.008, 'M_Cloth_White', seg=5)
    a.tube([(0.0, 0.05, -0.30), (0.01, 0.07, -0.06)], [0.028, 0.02], 'M_Cloth_Beige', seg=8)  # a loaf
    for x, y in ((0.03, -0.05), (-0.03, -0.02), (0.02, 0.01)):
        ball(a, (x, y, -0.20), 0.035, 'M_Paint_Green', seg=8, rings=5)
    return a


def umbrella():
    a = make('Umbrella')
    a.tube([(0, 0, -0.06), (0, 0, 0.72)], 0.008, STEEL, seg=6)
    a.tube([(0, 0, -0.10), (0, 0, 0.03)], 0.014, BROWN, seg=8)
    n = 8
    ring = []
    for r, z in ((0.02, 0.76), (0.22, 0.735), (0.40, 0.65), (0.52, 0.52)):
        ring.append([(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n)])
    a.grid(ring, 'M_Cloth_Navy', close_u=True, smooth=False, flip=True)
    a.grid([[(x, y, z - 0.004) for x, y, z in row] for row in ring], 'M_Cloth_Navy', close_u=True, smooth=False)
    a.cyl(0.012, 0.06, (0, 0, 0.785), STEEL, seg=6)
    return a


def phone():
    a = make('Phone', 200)
    a.box((0.072, 0.010, 0.148), (0, 0, 0.03), BLACK, bevel=0.004)
    a.box((0.064, 0.002, 0.136), (0, 0.006, 0.03), 'M_Light_Blue')
    return a


def dog():
    a = make('Dog')
    coat = 'M_Hair_Brown'
    rows = []
    for y, z, r, h in ((-0.33, 0.44, 0.055, 0.07), (-0.24, 0.42, 0.095, 0.125), (-0.10, 0.405, 0.095, 0.12), (0.06, 0.42, 0.080, 0.095), (0.20, 0.43, 0.085, 0.10), (0.29, 0.44, 0.045, 0.06)):
        rows.append([(r * math.cos(2 * math.pi * k / 14), y, z + h * math.sin(2 * math.pi * k / 14)) for k in range(14)])
    a.grid(rows, coat, close_u=True)
    ball(a, (0, 0.285, 0.44), 0.05, coat, seg=10, rings=6)
    a.tube([(0, -0.28, 0.46), (0, -0.37, 0.57), (0, -0.41, 0.63)], [0.075, 0.062, 0.06], coat, seg=12)  # neck
    ball(a, (0, -0.43, 0.655), 0.072, coat, (0.9, 1.1, 0.95))
    a.tube([(0, -0.45, 0.645), (0, -0.54, 0.625), (0, -0.575, 0.622)], [0.05, 0.036, 0.028], coat, seg=10)  # muzzle
    ball(a, (0, -0.588, 0.632), 0.017, BLACK, seg=8, rings=5)
    for s in (-1, 1):
        ball(a, (s * 0.043, -0.487, 0.678), 0.011, BLACK, seg=8, rings=5)
        a.tube([(s * 0.05, -0.405, 0.715), (s * 0.085, -0.415, 0.675), (s * 0.088, -0.425, 0.61)], [0.022, 0.03, 0.012], 'M_Hair_Dark', seg=7)
    a.tube([(0, 0.28, 0.47), (0, 0.37, 0.53), (0, 0.44, 0.62), (0, 0.45, 0.70)], [0.026, 0.022, 0.017, 0.008], coat, seg=8)
    a.tube([(-0.066, -0.335, 0.535), (0, -0.385, 0.50), (0.066, -0.335, 0.535), (0, -0.29, 0.60), (-0.066, -0.335, 0.535)], 0.008, RED, seg=5)
    return a


def dog_leg():
    a = make('Dog_Leg', 600)
    a.tube([(0, 0, 0.08), (0, 0.012, -0.06), (0, 0.0, -0.16), (0, -0.004, -0.27)], [0.048, 0.034, 0.02, 0.018], 'M_Hair_Brown', seg=9)
    ball(a, (0, -0.02, -0.28), 0.026, 'M_Hair_Dark', (0.9, 1.35, 0.7), seg=9, rings=5)
    return a


def pram():
    a = make('Pram', 6000)
    cloth = 'M_Cloth_Navy'
    rows = []
    for z, w, y0, y1 in ((0.50, 0.14, -0.30, 0.20), (0.56, 0.19, -0.38, 0.27), (0.72, 0.21, -0.42, 0.30)):
        rows.append([(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)])
    a.grid(rows, cloth, close_u=True, smooth=False)
    a.quad([(-0.14, 0.20, 0.50), (0.14, 0.20, 0.50), (0.14, -0.30, 0.50), (-0.14, -0.30, 0.50)], cloth)
    a.box((0.36, 0.42, 0.03), (0, -0.17, 0.70), 'M_Cloth_White', bevel=0.012)  # blanket
    hood = []
    for k in range(7):
        t = math.radians(8 + 24 * k)
        hood.append([(x, 0.08 + 0.26 * math.cos(t) * q, 0.72 + 0.30 * math.sin(t) * q) for x, q in ((-0.21, 0.75), (-0.19, 0.95), (0, 1.0), (0.19, 0.95), (0.21, 0.75))])
    a.grid(hood, cloth)
    a.grid([row[::-1] for row in hood], 'M_Cloth_Grey')
    ball(a, (0, 0.10, 0.76), 0.075, 'M_Skin_Fair')  # the baby's head on the pillow
    ball(a, (0, 0.115, 0.785), 0.078, 'M_Cloth_White')
    for s in (-1, 1):
        a.tube([(s * 0.22, -0.30, 0.17), (s * 0.21, 0.0, 0.50), (s * 0.21, 0.30, 0.86), (s * 0.20, 0.45, 1.02)], 0.012, STEEL, seg=6)
        a.tube([(s * 0.22, 0.28, 0.17), (s * 0.21, 0.02, 0.50)], 0.012, STEEL, seg=6)
        for y in (-0.30, 0.28):
            a.cyl(0.13, 0.03, (s * 0.25, y, 0.13), 'M_Rubber_Black', axis='x', seg=20)
            a.cyl(0.10, 0.034, (s * 0.25, y, 0.13), STEEL, axis='x', seg=20)
    a.tube([(-0.20, 0.45, 1.02), (0.20, 0.45, 1.02)], 0.016, BLACK, seg=8)
    for y in (-0.30, 0.28):
        a.tube([(-0.25, y, 0.13), (0.25, y, 0.13)], 0.009, STEEL, seg=6)
    a.box((0.34, 0.40, 0.02), (0, 0.0, 0.24), 'M_Cloth_Grey')
    return a


def bicycle():
    a = make('Bicycle', 5000)
    paint = 'M_Paint_Green'
    head, crank, seat, back, front = (0, -0.36, 0.78), (0, 0.02, 0.29), (0, 0.17, 0.80), (0, 0.50, 0.34), (0, -0.53, 0.34)
    for p, q, r in ((head, (0, 0.13, 0.72), 0.016), ((0, -0.37, 0.70), crank, 0.018), (crank, seat, 0.016)):
        a.tube([p, q], r, paint, seg=8)
    a.tube([(0, -0.33, 0.90), (0, -0.375, 0.68)], 0.019, paint, seg=8)
    for s in (-1, 1):
        a.tube([(0, -0.375, 0.68), (s * 0.05, -0.41, 0.60), (s * 0.05, front[1], front[2])], 0.011, paint, seg=6)
        a.tube([(s * 0.02, 0.13, 0.70), (s * 0.055, back[1], back[2])], 0.008, paint, seg=6)
        a.tube([(s * 0.03, 0.02, 0.29), (s * 0.055, back[1], back[2])], 0.009, paint, seg=6)
        a.tube([(0, -0.31, 0.98), (s * 0.12, -0.33, 1.02), (s * 0.28, -0.21, 1.00)], 0.011, STEEL, seg=6)
        a.tube([(s * 0.28, -0.21, 1.00), (s * 0.29, -0.12, 0.99)], 0.016, BLACK, seg=7)
        a.box((0.09, 0.06, 0.02), (s * 0.13, 0.02 - s * 0.12, 0.29 - s * 0.12), BLACK)
        a.tube([(s * 0.06, 0.02, 0.29), (s * 0.08, 0.02 - s * 0.12, 0.29 - s * 0.12)], 0.010, STEEL, seg=6)
    a.tube([(0, -0.33, 0.90), (0, -0.31, 0.98)], 0.013, STEEL, seg=7)
    a.tube([seat, (0, 0.19, 0.90)], 0.012, STEEL, seg=7)
    a.box((0.15, 0.25, 0.05), (0, 0.20, 0.925), BROWN, bevel=0.022, seg=2)
    a.cyl(0.085, 0.012, (0.035, 0.02, 0.29), STEEL, axis='x', seg=20)
    for yc in (back[1], front[1]):  # mudguards
        rows = [[(x, yc + 0.365 * math.cos(math.radians(d)), 0.34 + 0.365 * math.sin(math.radians(d))) for x in (-0.03, 0.03)] for d in range(15, 171, 15)]
        a.grid(rows, paint, flip=True)
        a.grid([r[::-1] for r in rows], paint, flip=True)
    a.box((0.26, 0.20, 0.16), (0, -0.50, 0.86), BROWN, bevel=0.02)  # basket
    a.box((0.05, 0.03, 0.05), (0, -0.62, 0.80), 'M_Light_White')
    a.box((0.04, 0.02, 0.04), (0, 0.88, 0.50), 'M_Light_Red')
    return a


def wheel():
    a = make('Wheel', 1500)
    n = 24
    for r, t, m in ((0.325, 0.016, 'M_Rubber_Black'), (0.305, 0.009, STEEL)):
        a.tube([(0, r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n + 1)], t, m, seg=6)
    for k in range(9):
        t = 2 * math.pi * k / 9
        a.tube([(0, 0, 0), (0, 0.30 * math.cos(t), 0.30 * math.sin(t))], 0.003, STEEL, seg=4)
    a.cyl(0.022, 0.09, (0, 0, 0), STEEL, axis='x', seg=10)
    return a


def football():
    a = make('Football', 1200)
    ball(a, (0, 0, 0), 0.11, WHITE, seg=20, rings=11)
    g = (1 + 5 ** 0.5) / 2
    for p in [(0, s, t * g) for s in (-1, 1) for t in (-1, 1)] + [(s, t * g, 0) for s in (-1, 1) for t in (-1, 1)] + [(t * g, 0, s) for s in (-1, 1) for t in (-1, 1)]:
        k = 0.104 / math.sqrt(1 + g * g)
        ball(a, tuple(v * k for v in p), 0.028, BLACK, seg=8, rings=5)
    return a


def stall(name, cloth, goods):
    a = Asset('SM_Life_' + name, 'Life', 9000)
    for x in (-1.45, 1.45):
        for y, h in ((-1.35, 2.15), (0.95, 2.55)):
            a.tube([(x, y, 0), (x, y, h)], 0.022, STEEL, seg=6)
    # striped awning: six strips
    for k in range(12):
        x0, x1 = -1.8 + 0.3 * k, -1.5 + 0.3 * k
        m = cloth if k % 2 else 'M_Cloth_White'
        a.quad([(x0, -1.75, 2.10), (x1, -1.75, 2.10), (x1, 1.15, 2.62), (x0, 1.15, 2.62)], m, both=True)
        a.box((0.3, 0.012, 0.24), ((x0 + x1) / 2, -1.756, 1.98), m)
    a.box((3.0, 1.1, 0.05), (0, -0.55, 0.78), 'M_Wood_Bench', rot=(8, 0, 0))
    a.box((3.0, 0.012, 0.67), (0, -1.10, 0.385), cloth)
    import random
    rnd = random.Random(name)
    if goods == 'fruit':
        for r in range(3):
            for k in range(7):
                x, y = -1.26 + 0.42 * k, -0.90 + 0.34 * r
                z = 0.81 + 0.045 * r
                a.box((0.40, 0.31, 0.09), (x, y, z), 'M_Wood_Bench')
                m = ('M_Paint_Red', 'M_Hard_Court_Orange', 'M_Paint_Green', 'M_Glass_Yellow', 'M_Seat_Granata', 'M_Leather_Brown', 'M_Cloth_Green')[(k * 3 + r * 2) % 7]
                for i in range(4):
                    for j in range(3):
                        a.cyl(0.042, 0.06, (x - 0.14 + 0.093 * i, y - 0.09 + 0.09 * j, z + 0.065), m, seg=7, r2=0.022)
    elif goods == 'flowers':
        for r in range(3):
            for k in range(9):
                x, y, z = -1.28 + 0.32 * k, -0.92 + 0.34 * r, 0.80 + 0.045 * r
                a.cyl(0.085, 0.20, (x, y, z + 0.10), rnd.choice((STEEL, 'M_Paint_Green', 'M_Cloth_White')), seg=8, r2=0.10)
                m = ('M_Paint_Red', 'M_GTT_Yellow', 'M_Cloth_White', 'M_Paint_Maroon', 'M_Hard_Court_Orange')[(k * 2 + r) % 5]
                for i in range(6):
                    t = math.pi * i / 3 + k
                    a.tube([(x, y, z + 0.18), (x + 0.07 * math.cos(t), y + 0.07 * math.sin(t), z + 0.38)], 0.005, 'M_Paint_Green', seg=3)
                    ball(a, (x + 0.075 * math.cos(t), y + 0.075 * math.sin(t), z + 0.40), 0.035, m, seg=6, rings=4)
    elif goods == 'cheese':
        a.box((3.0, 0.02, 0.42), (0, -1.08, 1.12), 'M_Polycarbonate')
        for r in range(2):
            for k in range(6):
                x, y, z = -1.22 + 0.48 * k, -0.80 + 0.42 * r, 0.83 + 0.05 * r
                m = ('M_GTT_Yellow', 'M_Cloth_Beige', 'M_Plaster_Yellow', 'M_Cloth_White')[(k + r) % 4]
                for i in range(1 + (k + r) % 3):
                    a.cyl(0.16, 0.09, (x, y, z + 0.05 + 0.095 * i), m, seg=14)
        for k in range(9):
            a.cyl(0.035, 0.34, (-1.2 + 0.3 * k, 0.70, 2.18), 'M_Paint_Maroon', seg=8)
        a.tube([(-1.45, 0.70, 2.38), (1.45, 0.70, 2.38)], 0.012, STEEL, seg=5)
    elif goods == 'house':
        for r in range(3):
            for k in range(8):
                x, y, z = -1.24 + 0.355 * k, -0.90 + 0.34 * r, 0.81 + 0.045 * r
                m = rnd.choice(('M_Paint_Blue', 'M_Paint_Red', 'M_Paint_Green', 'M_GTT_Yellow', STEEL, 'M_Cloth_White'))
                if (k + r) % 2:
                    a.cyl(0.11, 0.17, (x, y, z + 0.085), m, seg=12, r2=0.14)
                else:
                    a.box((0.27, 0.20, 0.13), (x, y, z + 0.07), m, bevel=0.015)
        for k in range(7):
            x = -1.2 + 0.4 * k
            a.tube([(x, 0.72, 0.9), (x, 0.80, 2.2)], 0.012, 'M_Wood_Bench', seg=5)
            a.box((0.28, 0.06, 0.12), (x, 0.80, 2.24), rnd.choice(('M_Paint_Blue', 'M_Paint_Red', 'M_Paint_Green')))
    else:
        cloths = ['M_Cloth_' + c for c in ('Navy', 'Grey', 'Beige', 'Wine', 'Green', 'White', 'Red', 'Sky')]
        for r in range(3):
            for k in range(8):
                a.box((0.30, 0.26, rnd.uniform(0.05, 0.16)), (-1.26 + 0.36 * k, -0.88 + 0.33 * r, 0.86 + 0.045 * r), rnd.choice(cloths), bevel=0.02)
        for k in range(9):
            x = -1.2 + 0.3 * k
            a.box((0.05, 0.42, 0.62), (x, 0.70, 2.05), rnd.choice(cloths), bevel=0.02)
        a.tube([(-1.45, 0.70, 2.42), (1.45, 0.70, 2.42)], 0.012, STEEL, seg=5)
    return a.collide((3.0, 1.1, 0.9), (0, -0.55, 0.45))


def lights():
    a = make('Lights', 6000)
    n = 40
    for rise, low in ((-0.9, 0.0), (-0.35, 0.55)):
        pts = [(-7 + 14 * k / n, 0, low + rise * (1 - (2 * k / n - 1) ** 2)) for k in range(n + 1)]
        a.tube(pts, 0.008, BLACK, seg=4)
        for k, p in enumerate(pts[1:-1]):
            ball(a, (p[0], 0, p[2] - 0.05), 0.035, 'M_Light_White', seg=6, rings=4)
    for k in range(5):  # a star in the middle
        t0, t1, t2 = (math.radians(90 + 72 * k + d) for d in (0, 36, 72))
        c = (0, 0, -0.35)
        p = [(c[0] + r * math.cos(t), 0, c[2] + r * math.sin(t)) for r, t in ((0.55, t0), (0.22, t1), (0.55, t2))]
        a.tube(p, 0.022, 'M_Light_White', seg=5)
    return a


def main():
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    kit = [briefcase(), backpack(), shopping(), umbrella(), phone(), dog(), dog_leg(), pram(), bicycle(), wheel(), football(), stall('Stall_Fruit', 'M_Paint_Green', 'fruit'),
           stall('Stall_Clothes', 'M_Paint_Red', 'clothes'), lights(),
           stall('Stall_Flowers', 'M_Cloth_Wine', 'flowers'), stall('Stall_Cheese', 'M_GTT_Yellow', 'cheese'), stall('Stall_House', 'M_Paint_Blue', 'house')]
    if 'stalls' in words:  # only the three stalls added later: export and picture
        for a, x in zip(kit[-3:], (-4.2, 0, 4.2)):
            a.export()
            a.place((x, 0, 0))
        nt.write_qa('A6_Street_Life_Stalls', kit[-3:])
        nt.studio((0, 0, 1), (0, -10, 2), 30)
        nt.camera((0, -0.4, 1.25), (1.5, -9.5, 2.1), 28)
        nt.render(nt.ART / 'renders' / 'A6_Street_Life_Stalls.jpg', (1500, 640), 20)
        return
    for a in kit:
        a.export()
    spots = [(-1.2, 0, 0.6), (-0.7, 0, 0.7), (-0.2, 0, 0.6), (0.6, 0, 0.6), (1.2, 0, 0.6), (2.0, 0, 0), None, (3.0, 0, 0), (4.4, 0, 0), None, (5.6, 0, 0.11), (-2.5, 7, 0), (2.5, 7, 0), (0, 10, 5), (-7.0, 13, 0), (0, 13, 0), (7.0, 13, 0)]
    for a, at in zip(kit, spots):
        a.place(at or (0, 0, -9))
    nt.save('Street_Life')
    nt.write_qa('A6_Street_Life', kit)
    if 'none' in words:
        return
    k, samples = (0.7, 10) if 'draft' in words else (1.0, 24)
    nt.studio((2, 4, 0.7), (2, -10, 2), 30)
    nt.camera((2.0, 0, 0.6), (4.5, -8.5, 2.2), 30)
    nt.render(nt.ART / 'renders' / 'A6_Street_Life_0.jpg', (round(1800 * k), round(620 * k)), samples)
    nt.camera((0, 8, 2.0), (0, -9, 3.4), 30)
    nt.render(nt.ART / 'renders' / 'A6_Street_Life_1.jpg', (round(1800 * k), round(760 * k)), samples)


if __name__ == '__main__':
    main()
