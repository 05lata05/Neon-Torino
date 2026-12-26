"""Romo, kebab and pizza in via San Marino (A7): a shop one walks into, in the ground floor of a real block of flats.

    blender --background --python art/tools/build_romo.py                    (or plain Python with bpy)
    npm run unreal ; python tools/street_scene.py --layout                    (afterwards: the open ground floor, the lamps)

Real data, OpenStreetMap: name, kind of food (kebab and pizza) and place of the shop (node 1913734830, via San Marino 90),
the wall it stands in (building 251372956: the model fills that wall from end to end), one step at the door
(`wheelchair=limited`), open late every night, hence always lit.
Invented details, because no photo could be looked at: everything else. The shop front, the lettering and its colours, the
counter with the two spits, the oven, the fridge, tables, tiles, the boards with generic words and no prices. No people, no
brands. A real shop: scenery only, never the target of a crime mission (docs/REALISM.md).
The panes of the glass front are left out, since clean glass cannot be seen, but nobody walks through them.

Frame: x = along the wall, -y = the street, z = 0 the street's level, pivot = middle of the wall.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from nt_art import Asset  # noqa: E402

NAME = 'SM_Romo'
WALL = [(-546.0, 764.0), (-540.0, 766.0)]  # the wall of the export (unreal/import/santa_rita_facades.json), [east, south]
FRONT = (-0.316, 0.949)
AT = ((WALL[0][0] + WALL[1][0]) / 2, (WALL[0][1] + WALL[1][1]) / 2)
W, H, DEPTH, FLOOR = math.dist(*WALL), 4.0, 7.2, 0.17
X = W / 2
CEILING = 3.05
DOOR = (0.55, 1.65)  # from, to along the wall
TILES, WALLS, WOOD, STEEL, BLACK, RED = 'M_Marble_White', 'M_Plaster_White', 'M_Wood_Bench', 'M_Metal_Grey', 'M_Metal_Black', 'M_Paint_Red'
STONE, WHITE, LIGHT, GLOW, FLOOR_MAT, DARK = 'M_Luserna_Stone', 'M_Paint_White', 'M_Light_White', 'M_Light_Red', 'M_Floor_Resin', 'M_Panel_Dark'
MEAT = 'M_Wood_Bench'  # the brown nearest to roast meat
rnd = random.Random(90)


def block(a, x0, x1, y0, y1, z0, z1, mat, solid=False, **kw):
    size, at = (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    a.box(size, at, mat, **kw)
    if solid:
        a.collide(size, at)


def shell(a):
    block(a, -X, X, 0.03, DEPTH, -0.3, FLOOR, FLOOR_MAT, solid=True)
    block(a, *DOOR, 0.0, 0.03, -0.1, FLOOR, STONE)
    block(a, DOOR[0] - 0.1, DOOR[1] + 0.1, -0.36, 0.0, -0.1, FLOOR - 0.07, STONE, solid=True, bevel=0.01)  # the step
    for x0, x1 in ((-X, -X + 0.14), (X - 0.14, X)):
        block(a, x0, x1, 0.14, DEPTH, FLOOR, H, WALLS, solid=True)
    block(a, -X, X, DEPTH - 0.14, DEPTH, FLOOR, H, WALLS, solid=True)
    block(a, -X, X, 0.14, DEPTH, CEILING, CEILING + 0.08, WHITE, solid=True)
    for x0, x1 in ((-X + 0.14, -X + 0.155), (X - 0.155, X - 0.14)):  # white tiles up to the height of a man
        block(a, x0, x1, 0.14, DEPTH - 0.14, FLOOR, 1.75, TILES)
        block(a, x0 - 0.005, x1 + 0.005, 0.14, DEPTH - 0.14, 1.75, 1.80, RED)
    block(a, -X + 0.14, X - 0.14, DEPTH - 0.155, DEPTH - 0.14, FLOOR, 2.05, TILES)


def front(a):
    for x0, x1 in ((-X, -X + 0.3), (X - 0.3, X)):  # pillars
        block(a, x0, x1, -0.05, 0.16, 0.0, 3.1, STONE, solid=True, bevel=0.01)
    block(a, -X, X, -0.03, 0.16, 3.05, H, WALLS, solid=True)
    # board with the name, lit from above by three small lamps
    block(a, -X + 0.12, X - 0.12, -0.16, -0.03, 3.12, 3.92, RED, bevel=0.015)
    block(a, -X + 0.08, X - 0.08, -0.18, -0.03, 3.08, 3.12, BLACK)
    text(a, 'ROMO', 0.66, (-1.05, -0.165, 3.51), (0, -1, 0), LIGHT, smooth=4)
    text(a, 'KEBAB', 0.27, (1.55, -0.165, 3.66), (0, -1, 0), LIGHT, smooth=3)
    text(a, 'PIZZA', 0.27, (1.55, -0.165, 3.35), (0, -1, 0), LIGHT, smooth=3)
    for x in (-2.0, 0.2, 2.2):
        a.tube([(x, -0.03, 3.95), (x, -0.42, 4.02), (x, -0.5, 3.92)], 0.012, BLACK, seg=6)
        a.cyl(0.05, 0.1, (x, -0.5, 3.88), BLACK, seg=10, r2=0.03)
    # shop windows: low wall, dark frames, the opening over the door
    for x0, x1 in ((-X + 0.3, DOOR[0]), (DOOR[1], X - 0.3)):
        block(a, x0, x1, 0.0, 0.14, 0.0, 0.62, TILES, solid=True)
        block(a, x0, x1, -0.03, 0.17, 0.62, 0.66, STONE)
        a.collide((x1 - x0, 0.06, 2.4), ((x0 + x1) / 2, 0.07, 1.86))
        n = max(1, round((x1 - x0) / 1.2))
        for i in range(n + 1):
            x = x0 + 0.025 + (x1 - x0 - 0.05) * i / n
            block(a, x - 0.025, x + 0.025, 0.04, 0.10, 0.66, 3.05, BLACK)
        for z in (0.68, 2.42, 3.02):
            block(a, x0, x1, 0.04, 0.10, z - 0.025, z + 0.025, BLACK)
    block(a, DOOR[0], DOOR[1], 0.04, 0.10, 2.395, 2.445, BLACK)
    block(a, DOOR[0], DOOR[1], 0.04, 0.10, 2.995, 3.05, BLACK)
    # the door stands open, turned into the shop
    x = DOOR[1] + 0.03
    for z0, z1 in ((FLOOR + 0.02, FLOOR + 0.22), (2.30, 2.38)):
        block(a, x - 0.02, x + 0.02, 0.12, 1.14, z0, z1, BLACK)
    for y in (0.15, 1.11):
        block(a, x - 0.02, x + 0.02, y - 0.03, y + 0.03, FLOOR + 0.02, 2.38, BLACK)
    a.cyl(0.016, 0.7, (x - 0.06, 1.02, 1.2), STEEL, seg=8)
    a.collide((0.06, 1.02, 2.2), (x, 0.63, 1.3))
    # a red neon in the window, on a dark board
    block(a, -2.35, -1.15, 0.12, 0.14, 1.95, 2.35, DARK)
    text(a, 'KEBAB', 0.26, (-1.75, 0.112, 2.15), (0, -1, 0), GLOW, smooth=3)


def spit(a, x, y, z):
    """Upright grill: steel back, glowing bars, the meat on its spit."""
    block(a, x - 0.30, x + 0.30, y + 0.20, y + 0.34, z, z + 1.0, STEEL, bevel=0.01)
    for k in range(4):
        block(a, x - 0.22, x + 0.22, y + 0.185, y + 0.2, z + 0.16 + 0.19 * k, z + 0.27 + 0.19 * k, GLOW)
    a.cyl(0.24, 0.03, (x, y, z + 0.05), STEEL, seg=20)
    a.cyl(0.012, 0.98, (x, y, z + 0.5), STEEL, seg=8)
    rows = [(0.02, 0.10)]  # slices one on the other, each a little different
    for k in range(24):
        r, h = 0.115 + 0.075 * math.sin(math.pi * (0.10 + 0.62 * k / 23)) + rnd.uniform(-0.006, 0.006), 0.12 + 0.03 * k
        rows += [(r - 0.012, h), (r, h + 0.008), (r - 0.003, h + 0.024)]
    a.lathe(rows + [(0.02, 0.85)], (x, y, z), MEAT, seg=20)
    block(a, x - 0.32, x + 0.32, y - 0.26, y + 0.34, z + 1.0, z + 1.05, STEEL)


def counter(a):
    # along the right wall, with the way for who works there behind it
    y0, y1, x0, x1 = 2.55, 6.1, 0.75, 1.40
    block(a, x0, x1, y0, y1, FLOOR, 1.02, TILES)
    block(a, x0 - 0.03, x0, y0, y1, 0.30, 0.42, RED)
    block(a, x0 - 0.06, x1 + 0.04, y0 - 0.04, y1, 1.02, 1.07, STEEL, bevel=0.008)
    a.collide((x1 - x0, y1 - y0, 1.0), ((x0 + x1) / 2, (y0 + y1) / 2, FLOOR + 0.5))
    # trays of salads behind a glass rail
    greens = ('M_Leaves_Tilia', 'M_Paint_Red', 'M_Plaster_Cream', 'M_Paint_Maroon', 'M_Leaves_Fagus', 'M_Plaster_Yellow')
    for i, mat in enumerate(greens):
        y = 3.0 + 0.27 * i
        block(a, 0.98, 1.34, y - 0.12, y + 0.12, 1.05, 1.13, STEEL)
        block(a, 1.0, 1.32, y - 0.10, y + 0.10, 1.09, 1.145, mat, bevel=0.02)
    a.tube([(0.80, 2.8, 1.07), (0.80, 2.8, 1.38), (0.80, 4.55, 1.38), (0.80, 4.55, 1.07)], 0.012, STEEL, seg=6)
    # till
    block(a, 0.88, 1.22, 5.15, 5.5, 1.07, 1.17, BLACK, bevel=0.01)
    a.box((0.02, 0.30, 0.22), (1.0, 5.32, 1.32), BLACK, rot=(0, -18, 0))
    # back bench with the two spits, under a hood
    bx = X - 0.16
    block(a, bx - 0.62, bx, 2.3, 6.1, FLOOR, 0.95, STEEL)
    a.collide((0.62, 3.8, 1.9), (bx - 0.31, 4.2, FLOOR + 0.95))
    for y in (2.85, 3.75):
        m = Asset('x', 'x', 0)  # modelled facing -y, then turned towards the shop
        spit(m, 0, 0, 0)
        for mat_index, mat in enumerate(m.slots):
            b = m.bm.copy()
            nt.bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index != mat_index], context='FACES')
            a._add(b, mat, nt.Matrix.Translation((bx - 0.36, y, 0.95)) @ nt.Matrix.Rotation(math.radians(-90), 4, 'Z'), uv='keep', smooth=mat == MEAT)
        m.bm.free()
    block(a, bx - 0.66, bx, 2.35, 4.25, 2.2, 2.55, STEEL, bevel=0.02)
    # pizza oven: two decks with their black mouths
    block(a, bx - 0.75, bx, 4.6, 5.9, 0.95, 1.75, STEEL, bevel=0.015)
    for z in (1.03, 1.39):
        block(a, bx - 0.765, bx - 0.75, 4.72, 5.78, z, z + 0.26, BLACK)
        block(a, bx - 0.80, bx - 0.765, 4.85, 5.65, z + 0.225, z + 0.245, STEEL)
    # boards above
    for i, y in enumerate((3.0, 4.25, 5.5)):
        block(a, bx - 0.05, bx + 0.0, y - 0.58, y + 0.58, 2.42 if i else 2.60, 2.98, BLACK)
        words = (('KEBAB', 'PANINO  PIADINA', 'PIATTO'), ('PIZZA', 'MARGHERITA', 'DIAVOLA'), ('BIBITE', 'ACQUA  ARANCIATA', 'BIRRA'))[i]
        text(a, words[0], 0.15, (bx - 0.055, y, 2.88), (-1, 0, 0), 'M_Light_Amber', smooth=2)
        for k, w in enumerate(words[1:] if i else words[1:2]):
            text(a, w, 0.09, (bx - 0.055, y, 2.71 - 0.13 * k), (-1, 0, 0), WHITE, smooth=2)


def room(a):
    # drinks fridge in the far corner
    x0, x1, y0, y1 = -X + 0.18, -X + 0.86, DEPTH - 0.86, DEPTH - 0.18
    block(a, x0, x1, y0 + 0.04, y1, FLOOR, 2.1, RED, solid=True)
    block(a, x0 + 0.05, x1 - 0.05, y0 + 0.02, y0 + 0.04, 0.42, 1.95, LIGHT)
    for z in (0.44, 0.82, 1.20, 1.58):
        block(a, x0 + 0.05, x1 - 0.05, y0 - 0.12, y0 + 0.03, z - 0.02, z, STEEL)
        for k in range(6):
            mat = ('M_Paint_Red', 'M_Leaves_Tilia', 'M_GTT_Yellow', 'M_Paint_Blue', 'M_Paint_White')[rnd.randrange(5)]
            a.cyl(0.033, 0.2, (x0 + 0.10 + 0.096 * k, y0 - 0.05, z + 0.10), mat, seg=8)
    for x in (x0 + 0.02, x1 - 0.02):
        block(a, x - 0.02, x + 0.02, y0 - 0.14, y0 + 0.04, FLOOR + 0.1, 2.1, BLACK)
    # three small tables along the left wall, a shelf at the window
    for y in (1.75, 3.35, 4.95):
        x = -X + 0.62
        block(a, x - 0.45, x + 0.32, y - 0.33, y + 0.33, 0.90, 0.935, WOOD, bevel=0.008)
        a.cyl(0.03, 0.72, (x, y, 0.54), BLACK, seg=8)
        a.cyl(0.21, 0.02, (x, y, FLOOR + 0.01), BLACK, seg=14)
        a.collide((0.77, 0.66, 0.78), (x - 0.06, y, FLOOR + 0.39))
        a.cyl(0.04, 0.10, (x - 0.3, y, 0.985), RED, seg=10)
        for s in (-1, 1):
            c = y + s * 0.62
            block(a, x - 0.2, x + 0.2, c - 0.19, c + 0.19, 0.60, 0.63, RED, bevel=0.006)
            block(a, x - 0.2, x + 0.2, c + s * 0.17, c + s * 0.19, 0.78, 1.02, RED, bevel=0.006)
            for u in (-0.17, 0.17):
                for v in (-0.16, 0.18):
                    top = 1.0 if v > 0 else 0.6
                    block(a, x + u - 0.012, x + u + 0.012, c + s * v - 0.012, c + s * v + 0.012, FLOOR, top, BLACK)
    block(a, -X + 0.32, DOOR[0] - 0.25, 0.18, 0.50, 1.08, 1.12, WOOD, bevel=0.006)
    a.collide((DOOR[0] + X - 0.57, 0.32, 0.95), ((DOOR[0] - 0.25 - X + 0.32) / 2, 0.34, FLOOR + 0.48))
    for x in (-2.3, -1.35, -0.4):
        a.cyl(0.17, 0.05, (x, 0.80, 0.82), RED, seg=16)
        a.cyl(0.02, 0.62, (x, 0.80, 0.49), STEEL, seg=8)
        a.cyl(0.19, 0.02, (x, 0.80, FLOOR + 0.01), STEEL, seg=16)
    # three pictures-to-be on the left wall: plain colours, and a clock that says it is late
    for y, mat in ((2.5, 'M_Paint_Teal'), (4.1, 'M_GTT_Yellow')):
        block(a, -X + 0.155, -X + 0.18, y - 0.38, y + 0.38, 1.95, 2.5, BLACK)
        block(a, -X + 0.18, -X + 0.185, y - 0.34, y + 0.34, 1.99, 2.46, mat)
    # lamps: panels in the ceiling
    for x, y in ((-1.5, 1.6), (-1.5, 3.7), (-1.5, 5.8), (0.95, 2.6), (0.95, 4.6)):
        block(a, x - 0.32, x + 0.32, y - 0.32, y + 0.32, CEILING - 0.015, CEILING, LIGHT)


def world(x, y):
    """The model's x, y -> [east, south]."""
    return AT[0] + FRONT[1] * x - FRONT[0] * y, AT[1] - FRONT[0] * x - FRONT[1] * y


def main():
    nt.reset()
    a = Asset(NAME, 'Landmarks', 45000)
    shell(a)
    front(a)
    counter(a)
    room(a)
    a.export()
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    old['landmarks'][NAME] = dict(at=list(AT), front=list(FRONT), openFront=[list(p) for p in WALL])
    lamps = [(-1.5, 1.6, 2.8, 18, 6), (-1.5, 5.0, 2.8, 18, 6), (1.1, 3.8, 2.8, 22, 6), (0.0, -1.0, 3.3, 14, 7)]
    old.setdefault('props', {})[NAME] = dict(lights=[[round(v, 2) for v in world(x, y)] + [z, cd, r] for x, y, z, cd, r in lamps], instances={})
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')
    a.place()
    nt.save('Romo')
    nt.write_qa('A7_Romo', [a])
    nt.studio((0, 0, 1.9), (-2.2, -7.5, 1.75), 30, sun=(50, 0, 160), ground=False)
    for x, y, z, cd, _r in lamps:
        light = bpy.data.lights.new('Lamp', 'POINT')
        light.energy, light.shadow_soft_size = cd * 6, 0.3
        o = bpy.data.objects.new('Lamp', light)
        o.location = (x, y, z - 0.15)
        bpy.context.scene.collection.objects.link(o)
    nt.render(nt.ART / 'renders' / 'A7_Romo_Front.jpg', (1100, 700), 20)
    nt.camera((0.9, 5.2, 1.2), (-0.6, 0.7, 1.75), 20)
    nt.render(nt.ART / 'renders' / 'A7_Romo_Inside.jpg', (1100, 700), 20)


if __name__ == '__main__':
    main()
