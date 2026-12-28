"""Kit of the shops one can enter (A4): the open shop front and the furniture that tools/shop_interiors.mjs puts in the rooms.

    blender --background --python art/tools/build_shop_kit.py            (`-- none`: only the files; `-- draft`: small pictures)

Contract: SM_Shop_Front has the pivot, the width (4.5 m) and the height (4 m) of SM_Facade_Ground_Shop, with a doorway 1.3 m wide and
no glass (City/ShopInteriors puts the panes). Furniture: pivot on the floor in the middle of its footprint, or for what stands against a
wall in the middle of its back edge; front = where the customer stands (Blender's -Y).

Invented details: everything. The pieces are the ones usual in Italian shops of each kind, sized by common standards (shelves of
1.25 m, counters 0.9-1.1 m high); every package is a plain noun without brand (M_Shop_Goods).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_art as nt  # noqa: E402
from build_facades import Piece  # noqa: E402
from nt_art import Asset  # noqa: E402

GOODS, STEEL, BLACK, WHITE, WOOD, LAMP, DARK = 'M_Shop_Goods', 'M_Metal_Grey', 'M_Metal_Black', 'M_Paint_White', 'M_Wood_Bench', 'M_Light_White', 'M_Panel_Dark'
BREAD, GLASS = 'M_Cloth_Beige', 'M_Glass_Dark'
RND = random.Random(5)


def make(name, budget=9000):
    return Asset('SM_Shop_' + name, 'Shops', budget)


def pack(a, x, y, z, w, d, h, row, col, back=False):
    """A package standing at x (left edge), its front at y (towards -Y), on the shelf z: three faces are enough."""
    u0, v0 = col / 8 + 0.004, row / 8 + 0.004
    u1, v1 = u0 + 0.117, v0 + 0.117
    s = -1 if not back else 1
    q = [(x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h)]
    a.quad(q if not back else [q[1], q[0], q[3], q[2]], GOODS, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    e = [(u0, v1 - 0.01), (u1, v1 - 0.01), (u1, v1), (u0, v1)]
    t = [(x, y, z + h), (x + w, y, z + h), (x + w, y - s * d, z + h), (x, y - s * d, z + h)]
    a.quad(t if not back else t[::-1], GOODS, uvs=e)
    for xx, flip in ((x, False), (x + w, True)):
        f = [(xx, y - s * d, z), (xx, y, z), (xx, y, z + h), (xx, y - s * d, z + h)]
        a.quad(f if flip == back else f[::-1], GOODS, uvs=[(u0, v0), (u0 + 0.01, v0), (u0 + 0.01, v1), (u0, v1)])


def row_of(a, x0, x1, y, z, room, rows, depth=0.22, back=False):
    """Goods side by side from x0 to x1: blocks of the same package, as on real shelves."""
    x = x0
    while x < x1 - 0.05:
        r, c = RND.choice(rows), RND.randrange(8)
        w = {3: 0.085, 7: 0.20, 6: 0.09}.get(r, RND.uniform(0.09, 0.16))
        h = min(room - 0.03, {3: 0.30, 1: 0.11, 7: 0.24, 6: 0.07}.get(r, RND.uniform(0.15, 0.27)))
        for _ in range(RND.randint(2, 4)):
            if x + w > x1:
                return
            up = max(1, int((room - 0.03) / h)) if r in (1, 6) else 1
            for k in range(min(up, 3)):
                pack(a, x, y + (0.01 if back else -0.01) * RND.random(), z + k * h, w - 0.006, depth, h - 0.002, r, c, back)
            x += w


def gondola(name, rows, height=1.75, boards=5):
    """Shelf of a shop, 1.25 m, goods on both sides."""
    a = make(name, 14000)
    a.box((1.25, 0.05, height), (0, 0, height / 2), WHITE)
    a.box((1.25, 0.92, 0.12), (0, 0, 0.06), DARK)
    step = (height - 0.16) / boards
    for s in (-1, 1):
        for k in range(boards):
            z = 0.12 + k * step
            d = 0.42 if k == 0 else 0.36
            a.box((1.25, d, 0.025), (0, s * (d / 2 + 0.02), z + 0.012), WHITE)
            a.box((1.25, 0.012, 0.04), (0, s * (d + 0.025), z + 0.012), 'M_Paint_Red')
            row_of(a, -0.61, 0.61, s * (d + 0.005), z + 0.026, step - 0.03, rows, 0.24, back=s > 0)
    return a.collide((1.25, 0.92, height), (0, 0, height / 2))


def wall_shelf(name, rows, mat=WHITE, height=2.2, boards=6, depth=0.36):
    a = make(name, 9000)
    a.box((1.25, 0.03, height), (0, -0.015, height / 2), mat)
    for x in (-0.61, 0.61):
        a.box((0.03, depth, height), (x, -depth / 2, height / 2), mat)
    a.box((1.25, depth, 0.10), (0, -depth / 2, 0.05), mat)
    step = (height - 0.12) / boards
    for k in range(boards):
        z = 0.10 + k * step
        a.box((1.19, depth - 0.02, 0.022), (0, -depth / 2, z + 0.011), mat)
        row_of(a, -0.58, 0.58, -depth + 0.03, z + 0.023, step - 0.03, rows, depth - 0.12)
    return a.collide((1.25, depth, height), (0, -depth / 2, height / 2))


def fridge():
    a = make('Fridge', 9000)
    a.box((1.25, 0.80, 0.30), (0, -0.40, 0.15), WHITE)
    a.box((1.25, 0.06, 2.05), (0, -0.03, 1.02), WHITE)
    a.box((1.25, 0.70, 0.12), (0, -0.35, 2.05), WHITE)
    a.box((1.15, 0.05, 0.03), (0, -0.62, 1.975), LAMP)
    for x in (-0.61, 0.61):
        a.box((0.03, 0.70, 1.75), (x, -0.35, 1.15), WHITE)
    for k in range(4):
        z, d = 0.32 + k * 0.42, 0.68 - 0.07 * k
        a.box((1.19, d - 0.06, 0.02), (0, -0.03 - d / 2, z), STEEL)
        row_of(a, -0.58, 0.58, -d, z + 0.011, 0.37, (2, 2, 3, 2), 0.3)
    a.box((1.25, 0.03, 0.14), (0, -0.81, 0.36), 'M_Paint_Blue')
    return a.collide((1.25, 0.82, 2.1), (0, -0.41, 1.05))


def freezer():
    a = make('Freezer', 3000)
    a.box((1.9, 0.9, 0.80), (0, 0, 0.40), WHITE, bevel=0.03, seg=2)
    for x0 in (-0.90, 0.02):
        for k in range(4):
            pack(a, x0 + 0.02 + k * 0.215, -0.38, 0.55, 0.2, 0.7, 0.24, 4 if k % 2 else 2, RND.randrange(8))
    a.box((1.9, 0.05, 0.06), (0, -0.43, 0.83), STEEL)
    a.box((1.9, 0.05, 0.06), (0, 0.43, 0.83), STEEL)
    for x in (-0.93, 0, 0.93):
        a.box((0.04, 0.9, 0.06), (x, 0, 0.83), STEEL)
    return a.collide((1.9, 0.9, 0.86), (0, 0, 0.43))


def checkout():
    a = make('Checkout', 3000)
    a.box((0.65, 2.1, 0.86), (0, 0, 0.43), 'M_Panel_Granata', bevel=0.02)
    a.box((0.55, 1.3, 0.03), (0, -0.35, 0.875), 'M_Rubber_Black')
    a.box((0.70, 0.05, 0.05), (0, -1.05, 0.88), STEEL)
    a.box((0.55, 0.60, 0.05), (0, 0.72, 0.87), STEEL)
    a.box((0.05, 0.05, 0.55), (0.26, 0.42, 1.12), BLACK)
    a.box((0.36, 0.05, 0.27), (0.12, 0.42, 1.40), BLACK, rot=(-12, 0, 0))
    a.box((0.32, 0.006, 0.23), (0.12, 0.452, 1.40), 'M_Light_Blue', rot=(-12, 0, 0))
    a.box((0.50, 0.40, 0.12), (0.62, 0.42, 0.82), BLACK)
    a.tube([(-0.28, 0.9, 0.86), (-0.28, 0.9, 2.05)], 0.02, STEEL, seg=6)
    a.box((0.26, 0.10, 0.26), (-0.28, 0.9, 2.15), LAMP, bevel=0.02)
    row_of(a, -0.22, 0.2, -0.5, 0.892, 0.28, (0, 2, 4), 0.14)
    return a.collide((0.65, 2.1, 0.9), (0, 0, 0.45))


def till(a, x, y, z):
    a.box((0.34, 0.34, 0.10), (x, y, z + 0.05), BLACK, bevel=0.01)
    a.box((0.30, 0.03, 0.22), (x, y - 0.02, z + 0.24), BLACK, rot=(12, 0, 0))
    a.box((0.08, 0.14, 0.03), (x - 0.30, y - 0.08, z + 0.02), DARK, bevel=0.008)


def counter():
    a = make('Counter', 2500)
    a.box((1.8, 0.60, 0.95), (0, 0, 0.475), WOOD)
    a.box((1.9, 0.70, 0.04), (0, 0, 0.97), WHITE, bevel=0.008)
    a.box((1.8, 0.02, 0.10), (0, -0.305, 0.06), DARK)
    till(a, 0.55, 0.05, 0.99)
    for k in range(3):
        pack(a, -0.75 + 0.17 * k, -0.2, 0.99, 0.14, 0.12, 0.2, 4, k + 1)
    return a.collide((1.9, 0.70, 1.0), (0, 0, 0.5))


def bar():
    """Bar counter with the coffee machine; the customer's side is the front."""
    a = make('Bar_Counter', 9000)
    a.box((3.0, 0.62, 1.05), (0, 0, 0.525), WOOD)
    for k in range(7):
        a.box((0.36, 0.02, 0.72), (-1.26 + 0.42 * k, -0.32, 0.60), 'M_Panel_Granata', bevel=0.01)
    a.box((3.1, 0.78, 0.05), (0, -0.03, 1.08), 'M_Marble_Green', bevel=0.012)
    a.tube([(-1.5, -0.46, 0.22), (1.5, -0.46, 0.22)], 0.022, 'M_Metal_Bronze', seg=8)
    for x in (-1.4, 0, 1.4):
        a.tube([(x, -0.46, 0.22), (x, -0.31, 0.22)], 0.012, 'M_Metal_Bronze', seg=6)
    # coffee machine, two groups
    x, z = -0.75, 1.105
    a.box((0.80, 0.46, 0.12), (x, 0.10, z + 0.06), STEEL, bevel=0.02, seg=2)
    a.box((0.80, 0.30, 0.34), (x, 0.18, z + 0.29), 'M_Paint_Red', bevel=0.04, seg=3)
    a.box((0.76, 0.44, 0.05), (x, 0.11, z + 0.47), STEEL, bevel=0.015)
    for g in (-0.18, 0.18):
        a.cyl(0.045, 0.07, (x + g, 0.30, z + 0.27), STEEL)
        a.tube([(x + g, 0.30, z + 0.23), (x + g, 0.44, z + 0.20)], 0.014, BLACK, seg=6)
    for i in range(6):
        for j in range(2):
            a.cyl(0.032, 0.05, (x - 0.30 + 0.12 * i, 0.02 + 0.10 * j, z + 0.52), WHITE, seg=10, r2=0.038)
    a.cyl(0.07, 0.34, (x - 0.55, 0.12, z + 0.17), BLACK, seg=12, r2=0.09)  # grinder
    # glass case with croissants, saucers in a row, till
    for k in range(5):
        a.cyl(0.075, 0.012, (0.0 + 0.17 * k, -0.27, z + 0.006), WHITE, seg=14)
        a.cyl(0.032, 0.05, (0.0 + 0.17 * k, -0.27, z + 0.035), WHITE, seg=10, r2=0.04)
    a.box((0.70, 0.36, 0.02), (0.45, 0.06, z + 0.01), STEEL)
    for r in range(2):
        for k in range(5):
            y = -0.02 + 0.15 * r
            a.tube([(0.18 + 0.13 * k, y - 0.045, z + 0.035), (0.21 + 0.13 * k, y, z + 0.06), (0.18 + 0.13 * k, y + 0.045, z + 0.035)], [0.012, 0.034, 0.012], BREAD, seg=7)
    a.box((0.70, 0.36, 0.015), (0.45, 0.06, z + 0.30), STEEL)
    for sx in (0.11, 0.79):
        for sy in (-0.11, 0.23):
            a.box((0.015, 0.015, 0.30), (sx, sy, z + 0.15), STEEL)
    till(a, 1.22, 0.08, z)
    return a.collide((3.1, 0.80, 1.12), (0, 0, 0.56))


def bottle(a, x, y, z, k):
    mat = ('M_Glass_Dark', 'M_Marble_Green', 'M_Glass_Yellow', 'M_Paint_Maroon', 'M_Glass_Bronze')[k % 5]
    a.cyl(0.036, 0.19, (x, y, z + 0.095), mat, seg=8)
    a.cyl(0.036, 0.05, (x, y, z + 0.215), mat, seg=8, r2=0.013, cap=False)
    a.cyl(0.013, 0.07, (x, y, z + 0.27), mat, seg=6)
    pack(a, x - 0.026, y - 0.037, z + 0.05, 0.052, 0.004, 0.09, 3, k % 8)


def bottles():
    a = make('Bottle_Wall', 14000)
    a.box((2.4, 0.04, 1.5), (0, -0.02, 1.85), WOOD)
    a.box((2.2, 0.01, 1.2), (0, -0.045, 1.90), 'M_Glass_Dark')
    a.box((2.4, 0.50, 0.92), (0, -0.25, 0.46), WOOD)
    a.box((2.44, 0.54, 0.04), (0, -0.26, 0.94), 'M_Marble_Green')
    for s in range(3):
        z = 1.35 + 0.40 * s
        a.box((2.3, 0.20, 0.025), (0, -0.14, z), 'M_Glass_Yellow' if s == 0 else WOOD)
        for k in range(18):
            if RND.random() < 0.92:
                bottle(a, -1.05 + 0.123 * k, -0.15, z + 0.013, RND.randrange(40))
    for k in range(8):
        a.cyl(0.03, 0.10, (-0.9 + 0.1 * k, -0.3, 1.01), 'M_Paint_Silver', seg=9, r2=0.034)
    a.box((2.3, 0.03, 0.03), (0, -0.06, 2.56), LAMP)
    return a.collide((2.4, 0.52, 2.6), (0, -0.26, 1.3))


def display(name, kind):
    """Refrigerated or plain counter with a glass front: bread, cakes, meat and cheese, ice cream."""
    a = make(name, 12000)
    a.box((1.8, 0.95, 0.72), (0, 0, 0.36), WHITE if kind != 'bread' else WOOD, bevel=0.015)
    a.box((1.8, 0.02, 0.14), (0, -0.48, 0.10), DARK)
    a.box((1.7, 0.80, 0.02), (0, -0.05, 0.76), STEEL)
    a.box((1.8, 0.40, 0.03), (0, 0.27, 1.26), STEEL)
    a.box((1.7, 0.02, 0.02), (0, 0.06, 1.235), LAMP)
    for x in (-0.89, 0.89):
        a.box((0.02, 0.85, 0.52), (x, -0.02, 0.99), STEEL)
    if kind == 'bread':
        for r in range(2):
            for k in range(7):
                x, y = -0.72 + 0.24 * k, -0.28 + 0.36 * r
                if (k + r) % 3:
                    a.tube([(x, y - 0.14, 0.81), (x, y, 0.835), (x, y + 0.14, 0.81)], [0.025, 0.06, 0.025], BREAD, seg=8)
                else:
                    a.cyl(0.11, 0.09, (x, y, 0.82), 'M_Leather_Brown', seg=12, r2=0.07)
    elif kind == 'cakes':
        for k in range(5):
            x, m = -0.68 + 0.34 * k, ('M_Leather_Brown', 'M_Cloth_White', 'M_Cloth_Red', 'M_Glass_Yellow', 'M_Eye_White')[k]
            a.cyl(0.15, 0.012, (x, -0.22, 0.79), WHITE, seg=18)
            a.cyl(0.13, 0.08, (x, -0.22, 0.835), m, seg=18)
            for q in range(6):
                t = math.pi * q / 3
                a.cyl(0.018, 0.03, (x + 0.095 * math.cos(t), -0.22 + 0.095 * math.sin(t), 0.89), 'M_Paint_Red' if k % 2 else 'M_Cloth_White', seg=7)
            for q in range(3):
                a.box((0.075, 0.075, 0.05), (x - 0.11 + 0.11 * q, 0.10, 0.80), m, bevel=0.012)
                a.box((0.075, 0.075, 0.05), (x - 0.11 + 0.11 * q, 0.24, 0.80), 'M_Lips' if q % 2 else BREAD, bevel=0.012)
    elif kind == 'deli':
        for k in range(8):
            x = -0.72 + 0.205 * k
            a.box((0.19, 0.28, 0.02), (x, -0.26, 0.785), WHITE)
            for q in range(4):
                a.box((0.15, 0.05, 0.035), (x, -0.36 + 0.066 * q, 0.81), ('M_Lips', 'M_Cloth_Wine', 'M_Lips', 'M_Seat_Granata')[k % 4], bevel=0.01, rot=(18, 0, 0))
            if k % 2:
                a.cyl(0.10, 0.11, (x, 0.12, 0.83), 'M_Glass_Yellow' if k % 4 == 1 else 'M_Cloth_Beige', seg=14)
            else:
                a.tube([(x, 0.0, 0.83), (x, 0.26, 0.83)], 0.055, 'M_Cloth_Wine', seg=10)
    else:
        for r in range(2):
            for k in range(6):
                m = ('M_Leather_Brown', 'M_Cloth_White', 'M_Lips', 'M_Paint_Green', 'M_Glass_Yellow', 'M_Cloth_Beige', 'M_Hair_Dark', 'M_Cloth_Wine')[(k + r * 5) % 8]
                x, y = -0.70 + 0.28 * k, -0.27 + 0.36 * r
                a.box((0.25, 0.33, 0.05), (x, y, 0.79), STEEL)
                for q in range(3):
                    a.cyl(0.075, 0.07, (x - 0.04 + 0.04 * (q % 2), y - 0.10 + 0.10 * q, 0.835), m, seg=9, r2=0.03)
    till(a, 0.62, 0.28, 1.275)
    return a.collide((1.8, 0.95, 1.28), (0, 0, 0.64))


def table():
    a = make('Table_Set', 5000)
    a.cyl(0.36, 0.03, (0, 0, 0.74), 'M_Marble_Cream', seg=24)
    a.cyl(0.03, 0.70, (0, 0, 0.37), BLACK, seg=10)
    a.cyl(0.22, 0.03, (0, 0, 0.015), BLACK, seg=18)
    for s in (-1, 1):
        y = s * 0.62
        a.box((0.40, 0.40, 0.03), (0, y, 0.455), WOOD, bevel=0.012)
        for x in (-0.17, 0.17):
            a.tube([(x, y - 0.17, 0), (x, y - 0.17, 0.45 if s > 0 else 0.86)], 0.013, BLACK, seg=6)
            a.tube([(x, y + 0.17, 0), (x, y + 0.17, 0.86 if s > 0 else 0.45)], 0.013, BLACK, seg=6)
        for z in (0.66, 0.80):
            a.box((0.36, 0.018, 0.09), (0, y + s * 0.17, z), WOOD, bevel=0.006)
    a.box((0.10, 0.06, 0.11), (0.08, 0.02, 0.81), STEEL)
    a.box((0.09, 0.05, 0.02), (0.08, 0.02, 0.87), 'M_Cloth_White')
    return a.collide((0.72, 1.0, 0.78), (0, 0, 0.39))


def clothes():
    a = make('Clothes_Rail', 9000)
    for x in (-0.65, 0.65):
        a.tube([(x, 0, 0.03), (x, 0, 1.45)], 0.016, STEEL, seg=8)
        a.box((0.04, 0.5, 0.03), (x, 0, 0.015), STEEL)
    a.tube([(-0.65, 0, 1.45), (0.65, 0, 1.45)], 0.016, STEEL, seg=8)
    cloths = ['M_Cloth_' + c for c in ('Navy', 'Grey', 'Beige', 'Wine', 'Green', 'Black', 'White', 'Red', 'Sky')]
    for k in range(14):
        x, m, ln = -0.56 + 0.086 * k, cloths[RND.randrange(9)], RND.uniform(0.62, 0.95)
        a.tube([(x, 0, 1.47), (x, 0, 1.40)], 0.004, STEEL, seg=5)
        rows = []
        for z, hw, t in ((1.40, 0.05, 0.012), (1.36, 0.19, 0.024), (1.10, 0.20, 0.030), (1.40 - ln, 0.23, 0.026)):
            rows.append([(x - t, -hw, z), (x + t, -hw, z), (x + t, hw, z), (x - t, hw, z)])
        a.grid(rows, m, close_u=True, flip=True)
    return a.collide((1.35, 0.5, 1.48), (0, 0, 0.74))


def fruit():
    a = make('Fruit_Stand', 14000)
    a.box((1.4, 0.95, 0.42), (0, 0, 0.21), WOOD)
    fruits = ('M_Paint_Red', 'M_Hard_Court_Orange', 'M_Glass_Yellow', 'M_Paint_Green', 'M_Leather_Brown', 'M_Seat_Granata')
    for r in range(3):
        for k in range(3):
            x, y, z = -0.46 + 0.46 * k, -0.33 + 0.33 * r, 0.50 + 0.14 * r
            a.box((0.44, 0.31, 0.03), (x, y, z), WOOD)
            for sy in (-0.15, 0.15):
                a.box((0.44, 0.015, 0.12), (x, y + sy, z + 0.05), WOOD)
            m = fruits[(k + 2 * r) % 6]
            for i in range(5):
                for j in range(3):
                    a.cyl(0.038, 0.06, (x - 0.17 + 0.085 * i, y - 0.09 + 0.09 * j, z + 0.07 + 0.015 * RND.random()), m, seg=7, r2=0.02)
            a.box((0.12, 0.006, 0.08), (x, y - 0.16, z + 0.14), WHITE)
    return a.collide((1.4, 0.95, 0.95), (0, 0, 0.47))


def barber():
    a = make('Barber_Place', 6000)
    a.box((1.0, 0.03, 1.15), (0, -0.015, 1.55), WOOD)
    a.box((0.88, 0.01, 1.03), (0, -0.035, 1.55), 'M_Paint_Silver')
    a.box((1.0, 0.32, 0.04), (0, -0.16, 0.88), 'M_Marble_Cream')
    for k in range(5):
        pack(a, -0.42 + 0.09 * k, -0.10, 0.90, 0.06, 0.05, 0.18, 5, 1 + k % 2)
    y = -1.05
    a.cyl(0.28, 0.04, (0, y, 0.02), STEEL, seg=20)
    a.cyl(0.05, 0.40, (0, y, 0.24), STEEL, seg=12)
    a.box((0.52, 0.52, 0.13), (0, y, 0.52), 'M_Panel_Granata', bevel=0.04, seg=2)
    a.box((0.48, 0.12, 0.60), (0, y - 0.28, 0.86), 'M_Panel_Granata', bevel=0.04, seg=2)
    a.box((0.26, 0.09, 0.16), (0, y - 0.29, 1.25), BLACK, bevel=0.03, seg=2)
    for x in (-0.29, 0.29):
        a.box((0.07, 0.42, 0.05), (x, y, 0.74), BLACK, bevel=0.015)
        a.box((0.03, 0.05, 0.22), (x, y - 0.12, 0.62), STEEL)
    a.box((0.36, 0.14, 0.03), (0, y + 0.42, 0.22), STEEL)
    return a.collide((0.6, 0.7, 1.3), (0, y, 0.65)).collide((1.0, 0.32, 0.9), (0, -0.16, 0.45))


def washer():
    a = make('Washing_Machine', 4000)
    a.box((0.70, 0.72, 1.75), (0, -0.36, 0.875), WHITE, bevel=0.015)
    a.cyl(0.23, 0.05, (0, -0.735, 0.68), STEEL, axis='y', seg=24)
    a.cyl(0.18, 0.02, (0, -0.765, 0.68), GLASS, axis='y', seg=24)
    a.box((0.60, 0.01, 0.16), (0, -0.725, 1.18), DARK)
    a.box((0.14, 0.012, 0.07), (0.15, -0.73, 1.18), 'M_Light_Blue')
    a.box((0.60, 0.01, 0.28), (0, -0.725, 1.50), 'M_Paint_Blue')
    return a.collide((0.70, 0.76, 1.75), (0, -0.38, 0.875))


def glasses():
    a = make('Wall_Glasses', 9000)
    a.box((1.25, 0.03, 2.1), (0, -0.015, 1.05), WHITE)
    a.box((1.25, 0.20, 0.7), (0, -0.12, 0.35), WOOD)
    for r in range(6):
        z = 0.88 + 0.20 * r
        a.box((1.18, 0.09, 0.012), (0, -0.07, z), STEEL)
        for k in range(6):
            x, m = -0.49 + 0.196 * k, (BLACK, 'M_Leather_Brown', 'M_Paint_Red', 'M_Paint_Blue')[(k * 3 + r) % 4]
            for e in (-0.034, 0.034):
                a.box((0.054, 0.008, 0.042), (x + e, -0.115, z + 0.03), m)
                a.box((0.044, 0.010, 0.032), (x + e, -0.115, z + 0.03), GLASS)
                a.box((0.005, 0.09, 0.006), (x + e * 1.8, -0.07, z + 0.042), m)
    a.box((1.18, 0.05, 0.03), (0, -0.05, 2.06), LAMP)
    return a.collide((1.25, 0.22, 2.1), (0, -0.11, 1.05))


def boxes():
    a = make('Wall_Boxes', 6000)
    a.box((1.25, 0.03, 2.1), (0, -0.015, 1.05), WHITE)
    for x in (-0.61, 0.61):
        a.box((0.03, 0.36, 2.1), (x, -0.18, 1.05), WHITE)
    for r in range(6):
        z = 0.08 + 0.34 * r
        a.box((1.19, 0.34, 0.022), (0, -0.18, z), WHITE)
        x = -0.58
        while x < 0.42:
            w, h = RND.uniform(0.14, 0.34), RND.uniform(0.10, 0.27)
            w = min(w, 0.58 - x)
            m = RND.choice(('M_Cloth_Beige', 'M_Paint_White', 'M_Paint_Blue', 'M_Paint_Teal', 'M_Metal_Black', 'M_Leather_Brown', 'M_Paint_Red', 'M_Metal_Grey'))
            a.box((w - 0.012, 0.24, h), (x + w / 2, -0.20, z + 0.012 + h / 2), m)
            a.box((w * 0.55, 0.004, h * 0.35), (x + w / 2, -0.322, z + 0.012 + h * 0.55), WHITE)
            x += w
    return a.collide((1.25, 0.36, 2.1), (0, -0.18, 1.05))


def mannequin():
    a = make('Mannequin', 4000)
    body, cloth = 'M_Eye_White', 'M_Cloth_Navy'
    a.cyl(0.19, 0.02, (0, 0, 0.01), STEEL, seg=18)
    a.tube([(0, 0.02, 0.02), (0, 0.02, 0.80)], 0.012, STEEL, seg=6)
    for s in (-1, 1):
        a.tube([(s * 0.09, 0, 0.05), (s * 0.095, -0.01, 0.48), (s * 0.085, 0, 0.90)], [0.045, 0.06, 0.085], 'M_Cloth_Beige', seg=10)
        a.tube([(s * 0.19, 0, 1.40), (s * 0.25, 0.02, 1.14), (s * 0.24, -0.05, 0.90)], [0.055, 0.046, 0.04], cloth, seg=9)
        a.tube([(s * 0.24, -0.05, 0.90), (s * 0.235, -0.07, 0.80)], [0.028, 0.022], body, seg=8)
    rows = []
    for z, rx, ry in ((0.84, 0.17, 0.115), (1.00, 0.155, 0.10), (1.12, 0.14, 0.095), (1.30, 0.175, 0.115), (1.42, 0.18, 0.09), (1.47, 0.08, 0.06)):
        rows.append([(rx * math.cos(math.pi * k / 8), ry * math.sin(math.pi * k / 8), z) for k in range(16)])
    a.grid(rows, cloth, close_u=True)
    a.tube([(0, 0, 1.45), (0, 0, 1.55)], 0.042, body, seg=10)
    rows = []
    for k in range(7):
        t = -math.pi / 2 + math.pi * k / 6
        rows.append([(max(0.004, 0.075 * math.cos(t)) * math.cos(math.pi * q / 7), max(0.004, 0.092 * math.cos(t)) * math.sin(math.pi * q / 7), 1.65 + 0.115 * math.sin(t)) for q in range(14)])
    a.grid(rows, body, close_u=True)
    return a.collide((0.5, 0.4, 1.75), (0, 0, 0.87))


def window_goods(name='Window_Goods', rows=(0, 4, 5)):
    a = make(name, 3000)
    a.box((1.1, 0.45, 0.42), (0, 0, 0.21), WHITE, bevel=0.01)
    for level, n in enumerate((5, 4, 2)):
        r = rows[level]
        for k in range(n):
            pack(a, (k - n / 2) * 0.19, -0.14 + 0.03 * level, 0.42 + 0.2 * level, 0.18, 0.16, 0.2, r, (k * 3 + level) % 8)
            pack(a, (k - n / 2) * 0.19, 0.06 - 0.03 * level, 0.42 + 0.2 * level, 0.18, 0.05, 0.2, r, (k + level) % 8, back=True)
    return a.collide((1.1, 0.45, 0.8), (0, 0, 0.4))


def chairs():
    """Three seats on a beam, as in every waiting room."""
    a = make('Waiting_Chairs', 3000)
    a.box((1.7, 0.05, 0.05), (0, -0.30, 0.36), BLACK)
    for x in (-0.62, 0.62):
        a.box((0.05, 0.05, 0.36), (x, -0.30, 0.18), BLACK)
        a.box((0.06, 0.50, 0.03), (x, -0.30, 0.015), BLACK, bevel=0.01)
    for k in (-1, 0, 1):
        x = k * 0.6
        a.box((0.50, 0.44, 0.035), (x, -0.33, 0.435), 'M_Paint_Blue', bevel=0.015)
        a.box((0.50, 0.035, 0.42), (x, -0.09, 0.68), 'M_Paint_Blue', rot=(8, 0, 0), bevel=0.015)
        a.box((0.04, 0.10, 0.30), (x, -0.13, 0.46), BLACK)
    return a.collide((1.8, 0.6, 0.45), (0, -0.3, 0.225))


def bed():
    """A hospital bed with its rails, the drip and the small cupboard; the head is at the wall."""
    a = make('Hospital_Bed', 6000)
    a.box((0.88, 1.95, 0.05), (-0.25, -1.05, 0.42), STEEL)
    for x in (-0.60, 0.10):
        for y in (-0.25, -1.85):
            a.tube([(x, y, 0.08), (x, y, 0.42)], 0.02, STEEL, seg=6)
            a.cyl(0.06, 0.03, (x, y, 0.06), BLACK, seg=10, rot=(0, 90, 0))
    a.box((0.86, 1.90, 0.13), (-0.25, -1.05, 0.51), 'M_Cloth_White', bevel=0.04)
    a.box((0.88, 1.15, 0.05), (-0.25, -1.44, 0.585), 'M_Paint_Teal', bevel=0.02)
    a.box((0.88, 0.18, 0.055), (-0.25, -0.86, 0.59), 'M_Cloth_White', bevel=0.02)
    a.box((0.58, 0.36, 0.11), (-0.25, -0.30, 0.62), 'M_Cloth_White', bevel=0.045)
    for y, h in ((-0.05, 0.98), (-2.03, 0.80)):
        a.box((0.90, 0.035, h - 0.42), (-0.25, y, (h + 0.42) / 2), WHITE, bevel=0.015)
    for x in (-0.71, 0.21):
        for z in (0.68, 0.78):
            a.tube([(x, -0.45, z), (x, -1.25, z)], 0.011, STEEL, seg=6)
        for y in (-0.45, -0.85, -1.25):
            a.tube([(x, y, 0.42), (x, y, 0.78)], 0.010, STEEL, seg=6)
    a.box((0.42, 0.40, 0.72), (0.50, -0.24, 0.38), WHITE, bevel=0.012)
    for z in (0.24, 0.52):
        a.box((0.14, 0.015, 0.02), (0.50, -0.45, z), STEEL)
    a.cyl(0.03, 0.12, (0.42, -0.24, 0.80), GLASS, seg=10)
    a.tube([(0.36, -0.62, 0.04), (0.36, -0.62, 1.85)], 0.012, STEEL, seg=6)
    a.box((0.36, 0.03, 0.03), (0.36, -0.62, 0.03), BLACK)
    a.box((0.03, 0.36, 0.03), (0.36, -0.62, 0.03), BLACK)
    a.tube([(0.26, -0.62, 1.84), (0.46, -0.62, 1.84)], 0.008, STEEL, seg=6)
    a.box((0.11, 0.035, 0.20), (0.45, -0.62, 1.70), 'M_Eye_White', bevel=0.015)
    a.tube([(0.45, -0.62, 1.60), (0.34, -0.66, 1.05), (0.12, -0.72, 0.66)], 0.004, 'M_Eye_White', seg=5)
    a.collide((0.95, 2.05, 0.65), (-0.25, -1.03, 0.325))
    return a.collide((0.45, 0.70, 0.76), (0.5, -0.35, 0.38))


def curtain():
    a = make('Bed_Curtain', 2500)
    a.tube([(0, 0, 2.15), (0, -1.9, 2.15)], 0.014, STEEL, seg=6)
    a.tube([(0, -1.88, 2.15), (0, -1.88, 0.02)], 0.014, STEEL, seg=6)
    rows = []
    for z in (0.35, 2.12):
        rows.append([(0.03 * math.sin(k * 1.35), -0.04 - 1.80 * k / 56, z) for k in range(57)])
    a.grid(rows, 'M_Paint_Teal')
    a.grid([[(x + 0.004, y, z) for x, y, z in reversed(r)] for r in rows], 'M_Paint_Teal')
    return a.collide((0.08, 1.9, 2.1), (0, -0.95, 1.05))


def desk():
    a = make('Desk', 3000)
    a.box((1.5, 0.75, 0.035), (0, 0, 0.735), WOOD, bevel=0.008)
    for x in (-0.70, 0.70):
        a.box((0.04, 0.68, 0.72), (x, 0, 0.36), WHITE)
    a.box((1.36, 0.02, 0.40), (0, -0.30, 0.50), WHITE)
    a.box((0.22, 0.16, 0.015), (-0.25, 0.05, 0.76), BLACK)
    a.box((0.04, 0.04, 0.16), (-0.25, 0.02, 0.84), BLACK)
    a.box((0.54, 0.03, 0.33), (-0.25, 0.0, 1.03), BLACK, bevel=0.008)
    a.box((0.50, 0.006, 0.28), (-0.25, 0.018, 1.03), 'M_Light_Blue')
    a.box((0.42, 0.14, 0.02), (-0.25, 0.25, 0.763), BLACK)
    for k in range(4):
        a.box((0.22, 0.30, 0.025), (0.42 + 0.01 * k, 0.02 - 0.008 * k, 0.766 + 0.026 * k), ('M_Cloth_White', 'M_Paint_Red', 'M_Cloth_White', 'M_Paint_Blue')[k])
    a.cyl(0.035, 0.10, (0.12, -0.18, 0.80), BLACK, seg=10)
    return a.collide((1.5, 0.75, 0.78), (0, 0, 0.39))


def front_desk():
    """The counter of a public office: a pane with a gap to speak through, papers and a screen, nothing to sell."""
    a = make('Front_Desk', 2500)
    a.box((1.86, 0.60, 0.95), (0, 0, 0.475), WHITE)
    a.box((1.9, 0.70, 0.04), (0, 0, 0.97), WOOD, bevel=0.008)
    a.box((1.86, 0.02, 0.10), (0, -0.305, 0.06), DARK)
    a.box((1.86, 0.012, 0.05), (0, -0.306, 0.80), 'M_Paint_Blue')
    a.box((0.40, 0.03, 0.26), (0.45, 0.12, 1.20), BLACK, bevel=0.008)
    a.box((0.04, 0.04, 0.12), (0.45, 0.14, 1.04), BLACK)
    a.box((0.20, 0.14, 0.012), (0.45, 0.14, 0.996), BLACK)
    for k in range(5):
        a.box((0.21, 0.297, 0.010), (-0.50 + 0.006 * k, 0.05 - 0.005 * k, 0.996 + 0.011 * k), 'M_Cloth_White')
    a.box((0.20, 0.05, 0.14), (-0.05, -0.18, 1.06), STEEL)
    a.box((0.17, 0.052, 0.11), (-0.05, -0.181, 1.06), 'M_Cloth_White')
    a.tube([(-0.22, -0.20, 0.99), (-0.20, -0.20, 1.12)], 0.005, 'M_Paint_Blue', seg=6)
    return a.collide((1.9, 0.70, 1.0), (0, 0, 0.5))


def cell():
    """The holding cell in the corner: bars on two sides, a bench at the wall."""
    a = make('Cell', 9000)
    def bars(x0, y0, x1, y1):
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / 0.12))
        for k in range(n + 1):
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            a.tube([(x, y, 0.02), (x, y, 2.38)], 0.011, BLACK, seg=6)
        for z in (0.04, 1.15, 2.38):
            a.box((abs(x1 - x0) + 0.04, abs(y1 - y0) + 0.04, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, z), BLACK)
    bars(-1.18, -2.08, 1.18, -2.08)
    bars(1.18, -2.08, 1.18, -0.03)
    bars(-1.18, -2.08, -1.18, -0.03)
    a.box((0.06, 0.07, 2.36), (-0.45, -2.08, 1.19), BLACK)
    a.box((0.06, 0.07, 2.36), (0.45, -2.08, 1.19), BLACK)
    a.box((0.14, 0.09, 0.20), (0.36, -2.09, 1.10), STEEL, bevel=0.01)
    a.box((2.1, 0.45, 0.05), (0, -0.25, 0.45), WOOD, bevel=0.01)
    for x in (-0.95, 0.95):
        a.box((0.05, 0.40, 0.43), (x, -0.25, 0.215), STEEL)
    return a.collide((2.4, 2.1, 2.4), (0, -1.05, 1.2))


def board():
    a = make('Notice_Board', 1500)
    a.box((1.4, 0.03, 0.9), (0, -0.015, 1.55), WOOD)
    a.box((1.32, 0.012, 0.82), (0, -0.034, 1.55), 'M_Cloth_Beige')
    for k in range(7):
        x, z = -0.50 + 0.33 * (k % 4) + (0.12 if k > 3 else 0), 1.74 - 0.38 * (k // 4)
        a.box((0.21, 0.004, 0.297), (x, -0.043, z), 'M_Cloth_White', rot=(0, (-3, 2, 0, 4, -2, 1, 3)[k], 0))
        a.box((0.16, 0.003, 0.05), (x, -0.046, z + 0.09), ('M_Paint_Blue', 'M_Paint_Red', 'M_Paint_Teal')[k % 3])
    return a.collide((1.4, 0.05, 0.9), (0, -0.025, 1.55))


def lamp():
    a = Asset('SM_Shop_Ceiling_Light', 'Shops', 300, collision=False)
    a.box((1.20, 0.30, 0.05), (0, 0, -0.025), WHITE)
    a.box((1.12, 0.22, 0.01), (0, 0, -0.054), LAMP)
    return a


def front():
    p = Piece('SM_Shop_Front', 4000)
    p.category = 'Shops'
    w, d0, d1 = 4.5, 1.60, 2.90
    for a, c in ((0, 0.28), (w - 0.28, w)):
        p.b(a, c, 0, 3.36, 0.12, -0.25, 'stone', bevel=0.01)
    for a, c in ((0.28, d0), (d1, w - 0.28)):
        p.b(a, c, 0, 0.40, 0.09, -0.25, 'stone', bevel=0.008)
        for x in (a, c - 0.06):
            p.b(x, x + 0.06, 0.40, 2.78, 0.06, -0.02, 'dark')
        p.b(a, c, 0.40, 0.46, 0.06, -0.02, 'dark')
        p.b(a, c, 2.72, 2.78, 0.06, -0.02, 'dark')
    p.b(0, w, 3.36, 4.0, 0.036, -0.25, 'dark')
    for z0, z1 in ((3.36, 3.42), (3.94, 4.0)):
        p.b(0, w, z0, z1, 0.14, 0, 'dark', bevel=0.01)
    p.b(0.28, w - 0.28, 2.78, 3.40, 0.10, -0.25, 'frame')
    p.b(d0 - 0.02, d1 + 0.02, 2.24, 2.30, 0.05, -0.03, 'dark')
    for s, x in ((-1, d0), (1, d1)):  # the two glass leaves, folded open inwards: only their frames
        for y in (-0.10, -0.66):
            p.box((0.04, 0.05, 2.15), (x, -y, 1.10), nt_trim(), strip=None)
        for z in (0.06, 2.15):
            p.box((0.04, 0.60, 0.07), (x, 0.38, z), nt_trim(), strip=None)
    p.need_collision = True
    for x0, x1 in ((0, d0), (d1, w)):
        p.collide((x1 - x0, 0.3, 3.0), ((x0 + x1) / 2, 0.08, 1.5))
    return p.collide((w, 0.3, 1.2), (w / 2, 0.08, 3.0))


def shutter():
    """The rolling shutter of a closed shop: same pivot and bay as the front."""
    p = Piece('SM_Shop_Shutter', 4000)
    p.category = 'Shops'
    x0, x1, top = 0.24, 4.26, 2.84
    z, step = 0.06, 0.09
    while z < top - 0.01:
        h = min(step, top - z)
        p.box((x1 - x0, 0.022, h - 0.012), ((x0 + x1) / 2, -0.115, z + h / 2), 'M_Metal_Grey', strip=None)
        z += step
    p.box((x1 - x0, 0.012, top), ((x0 + x1) / 2, -0.10, top / 2), 'M_Metal_Grey', strip=None)
    p.box((x1 - x0, 0.05, 0.08), ((x0 + x1) / 2, -0.12, 0.05), BLACK, strip=None)
    p.box((0.16, 0.05, 0.05), ((x0 + x1) / 2, -0.15, 0.14), BLACK, strip=None)
    p.need_collision = True
    return p.collide((x1 - x0, 0.2, top), ((x0 + x1) / 2, -0.03, top / 2))


def nt_trim():
    return BLACK


def main():
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    kit = [front(), shutter(), gondola('Shelf_Food', (0, 0, 1, 4, 2)), gondola('Shelf_Home', (5, 5, 5, 0)), wall_shelf('Wall_Food', (0, 1, 4, 3)), wall_shelf('Wall_Drinks', (3,), boards=5),
           wall_shelf('Wall_Pharmacy', (6, 6, 5), height=2.3, boards=8, depth=0.28), wall_shelf('Wall_Books', (7,), mat=WOOD), wall_shelf('Wall_Home', (5, 5, 4)), fridge(), freezer(),
           checkout(), counter(), bar(), bottles(), display('Display_Bread', 'bread'), display('Display_Cakes', 'cakes'), display('Display_Deli', 'deli'),
           display('Display_IceCream', 'ice'), table(), clothes(), fruit(), barber(), washer(), glasses(), boxes(), mannequin(), window_goods(), window_goods('Window_Pharmacy', (6, 6, 6)),
           chairs(), bed(), curtain(), desk(), cell(), board(), front_desk(), lamp()]
    for a in kit:
        a.export()

    for i, a in enumerate(kit):
        a.place(((i % 8) * 3.6 - 12.6, 5.5 * (i // 8), 0 if i < len(kit) - 1 else 2.8))
    nt.save('Shop_Kit')
    nt.write_qa('A4_Shop_Kit', kit)
    if 'none' in words:
        return
    k, samples = (0.7, 10) if 'draft' in words else (1.0, 24)
    nt.studio((0, 4, 0.7), (0, -10, 2), 40)
    for r in range((len(kit) + 7) // 8):
        nt.camera((0, 5.5 * r, 1.0), (0, 5.5 * r - 14.5, 4.6), 26 if r else 26)
        nt.render(nt.ART / 'renders' / ('A4_Shop_Kit_%d.jpg' % r), (round(1800 * k), round(520 * k)), samples)


if __name__ == '__main__':
    main()
