"""The six buildings that close piazza Santa Rita opposite the Santuario (A7), made with block_kit.py.

    blender --background --python art/tools/build_blocks_piazza_santa_rita.py                      (files and renders, all)
    blender --background --python art/tools/build_blocks_piazza_santa_rita.py -- SantaRita6        (only that one)
    ... -- SantaRita6 draft C:/some/folder                                                         (small render only)

Real data, OpenStreetMap: the outlines (metres [east, south] from the city's origin), the levels, which walls are shared.
From Google Earth, looked at only (allowed by the project owner; nothing copied or traced): the order of the bays on the street
fronts and their widths, judged by eye and then fitted to the outline (about 0.5-1 m), the railings, the colours, the set-back
top floors with their terrace, the hipped roofs, the white piers and the metal roof of piazza Santa Rita 8.
Invented details (no source shows them well): heights of the storeys (3 m above a 4 m ground floor), depth of loggias and
balconies, which shutters are down, the railings of the terraces, every side on a courtyard, the lower floors of corso Orbassano
126 (trees hide them), the ground floor of piazza Santa Rita 8. No shop name or trade mark is drawn.
Simplified: the small jogs of the fronts are flat, the rounded corner balconies of the towers have straight sides, piazza Santa
Rita 8 has one roof (its lower part behind is not modelled apart).

All but piazza Santa Rita 8 have no ground floor: they stand on the one of the exporter, whose shops one can enter
(`keepsGround` in art/placements.json). The renders show a plain grey block in its place.

Prints the rows for art/placements.json and does not write them.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from block_kit import Block  # noqa: E402

BRICK, WHITE, GREY, CREAM = 'M_Brick_Brown', 'M_Plaster_White', 'M_Plaster_Grey', 'M_Plaster_Cream'
SAGE, BLUE, SAND = 'M_Plaster_Sage', 'M_Plaster_Blue', 'M_Plaster_Sand'
TILES, PAINT = 'M_RoofTiles_Coppi', 'M_Paint_White'
COLOURS = dict(w=WHITE, g=GREY, c=CREAM, s=SAGE, b=BLUE, o=SAND)


def bays(text):
    """'B3 W3.5:b' -> [('B', 3.0), ('W', 3.5, 'M_Plaster_Blue')]"""
    out = []
    for word in text.split():
        word, _, colour = word.partition(':')
        kind = word.rstrip('0123456789.')
        out.append((kind, float(word[len(kind):]), *([COLOURS[colour]] if colour else [])))
    return 'flats', out


def rest(size):
    """Sides on a courtyard: a guess."""
    if size < 2.4:
        return bays('P1')
    return 'flats', [('W' if j % 2 else 'B', 3.0) for j in range(max(1, round(size / 3.2)))] if size > 5 else [('W', 3.0)]


# ---- no. 6, corner of corso Orbassano: white with loggias on the square, pale blue on the corso, terrace on top ----
SANTA_RITA_6 = dict(
    name='SM_Block_Santa_Rita_6', front=86, floors=8,
    outline=[(-89.9, -6.6), (-77.1, -7.3), (-76.1, 9.0), (-92.0, 23.0), (-104.9, 16.8), (-99.5, 5.1), (-94.2, 7.6), (-89.3, 3.3)],
    style=dict(wall=WHITE, kept='Facade_Block_Grey', first=4.0, rail='bars', rail_mat=PAINT, step=0.2, slab=WHITE, window=1.5, rest=rest,
               attic=dict(inset=1.8, wall=GREY), roof=TILES, inset=2.9, rise=1.6, over=0.5),
    sides={(86, 16.3): bays('W3.4 L3.2 L3.4 L3 W3.3'), (138, 21.2): bays('P3.4:g N1.9:b W3:b W3:b W3:b W2.6:b P1.2:b W2.8:w'),
           (205, 14.3): bays('W3.6:c W3.6:b W3.4:b W3.4:c'), (356, 12.8): bays('P1'), (294, 12.9): bays('P1:b'),
           (25, 5.9): bays('B3:o W2.6:o'), (318, 6.5): bays('B4:o N2:o'), (266, 9.9): bays('B3.6:o N1.6:o B4:o')})

# ---- no. 7, corner of via Barletta: loggias in a white frame on the square, sage green around the corner, hipped roof ----
SANTA_RITA_7 = dict(
    name='SM_Block_Santa_Rita_7', front=85, floors=8,
    outline=[(-77.1, -7.3), (-78.9, -30.6), (-82.2, -32.2), (-89.3, -35.8), (-92.3, -37.2), (-94.6, -32.3), (-104.0, -36.7), (-107.8, -29.0),
             (-91.0, -20.4), (-89.9, -6.6)],
    style=dict(wall=SAGE, kept='Facade_Block_Cream', first=4.0, rail='bars', rail_mat=PAINT, step=0.2, slab=WHITE, out=0.9, deep=0.5, rest=rest,
               roof=TILES, inset=3.9, rise=2.3, over=0.5, eaves=WHITE),
    sides={(85, 23.4): bays('W4.4 P0.5:w L3:w P0.3:w L5:w P0.2:w L3.6:w P0.3:w L3:w P0.5:w W2.9'), (26, 15): bays('W4 B3.2 P0.7 B3 W4'),
           (295, 5.4): bays('P1'), (25, 10.4): bays('P1'), (296, 8.6): bays('P1'), (176, 12.8): bays('P1'),
           (207, 18.9): bays('B3.5:o W3:o W2.8:o N1.6:o W2.8:o B4:o'), (265, 13.8): bays('B4:o N1.6:o W3:o N1.6:o B3.6:o')})

# ---- no. 8: dark ribbon windows between white piers, under a roof of metal sheets ----
SANTA_RITA_8 = dict(
    name='SM_Block_Santa_Rita_8', front=159, floors=3,
    outline=[(-74.1, -66.8), (-80.8, -52.6), (-73.2, -48.6), (-68.9, -50.3), (-51.6, -56.9), (-56.7, -70.9), (-71.2, -65.6)],
    style=dict(wall='M_Metal_Grey', frame=PAINT, shut=False, first=3.8, storey=3.1, base='M_Panel_Dark', shaft=WHITE, shaft_depth=0.45, belt='M_Panel_Dark', rest=lambda size: ('flats', [('P', 1.0)]),
               roof='M_Paint_Silver', inset=4.2, rise=1.3, over=0.9, eaves=WHITE),
    sides={(159, 23.1): ('shops', bays('C0.7 V4.4 C0.9 V0.9 C1.6 V4.2 C2 V2.1 C1.9 V2.2 C0.9')[1]), (207, 8.6): ('shops', bays('V2.2 C1.3 V2.4 C1.1')[1]),
           (295, 15.7): bays('P1:w'), (69, 14.9): bays('P1:w'), (339, 15.4): bays('W3:g W3:g W3:g W3:g W3:g'), (22, 3.1): bays('P1:g')})

# ---- the twin towers of via Tripoli 72 and 68: sand-coloured bands between white balconies that turn the corner ----
TOWER = dict(wall=SAND, kept='Facade_Block_Grey', first=4.0, rail='bars', rail_mat=PAINT, step=0.2, slab=WHITE, out=1.2, deep=0.5, rest=rest,
             roof=TILES, inset=3.2, rise=1.9, over=0.6)
TRIPOLI_72 = dict(
    name='SM_Block_Tripoli_72', front=114, floors=8,
    outline=[(12.2, -101.8), (9.1, -95.0), (7.4, -91.4), (6.5, -89.4), (4.6, -88.8), (-9.4, -95.2), (-7.4, -99.2), (-4.2, -105.9), (-1.0, -104.6),
             (0.2, -107.4), (1.3, -106.9)],
    style=dict(TOWER, attic=dict(inset=1.7, wall=WHITE, outline=[(12.2, -101.8), (5.9, -88.2), (-9.4, -95.2), (-4.2, -105.9)])),
    sides={(114, 13.7): bays('G3.9:w W3.2 W3 B3.4:w'), (162, 2): bays('G2:w'), (204, 15.4): bays('B3.2:w W3.4 W3.4 G5:w'),
           (296, 11.9): bays('P1:g'), (25, 12): bays('P5:w W3:w P4:w')})
TRIPOLI_68 = dict(
    name='SM_Block_Tripoli_68', front=114, floors=8,
    outline=[(16.7, -111.6), (20.7, -120.6), (25.7, -131.7), (25.0, -134.1), (12.3, -140.2), (6.5, -128.0), (10.5, -126.1), (8.9, -122.7),
             (6.4, -123.8), (3.5, -117.8), (5.8, -116.7)],
    style=dict(TOWER, attic=dict(inset=1.7, wall=WHITE, outline=[(16.7, -111.6), (26.2, -133.4), (12.3, -140.2), (9.6, -127.5), (5.8, -116.7)])),
    sides={(114, 22): bays('B3.4:w W3 W3 B2.6:w W3 W3 G4.2:w'), (73, 2.5): bays('G2:w'), (25, 14.1): bays('G4:w W3.4 B6.4:w'),
           (295, 13.5): bays('P1:g'), (205, 14.5): bays('P10:w W3:w')})

# ---- corso Orbassano 126: brown brick, pale bands, a set-back floor behind a terrace ----
ORBASSANO_126 = dict(
    name='SM_Block_Orbassano_126', front=140, floors=7,
    outline=[(-119.7, 26.1), (-107.4, 32.5), (-107.1, 36.0), (-125.1, 51.1), (-132.4, 42.3), (-125.3, 35.9), (-124.0, 34.7)],
    style=dict(wall=BRICK, kept='Facade_Block_Grey', first=4.0, band=WHITE, rail='bars', rail_mat='M_Metal_DarkGreen', step=0.2, slab='M_Concrete_Stadium',
               out=0.9, deep=0.4, window=1.4, rest=rest, attic=dict(inset=1.1, wall=GREY), roof=TILES, inset=2.0, rise=1.3, over=0.7),
    sides={(140, 23.5): bays('W3.2 W3.2 B2.5 W2.6 W2.6 B2.5 W3.3 W3.3'), (85, 3.5): bays('W3.5'), (27, 13.9): bays('W3.4 W3.4 B2.6 W3.6'),
           (230, 11.4): bays('P1:g'), (317, 11.4): bays('B4:o N1.6:o B4:o'), (296, 9.6): bays('P1:g')})

BLOCKS = dict(SantaRita6=SANTA_RITA_6, SantaRita7=SANTA_RITA_7, SantaRita8=SANTA_RITA_8, Tripoli72=TRIPOLI_72, Tripoli68=TRIPOLI_68,
              Orbassano126=ORBASSANO_126)
# name -> [(picture, bearing from the block to the camera, distance, height)]
VIEWS = dict(SantaRita6=[('Square', 112, 70, 22), ('Courtyard', 300, 60, 45)], SantaRita7=[('Square', 62, 75, 22), ('Courtyard', 240, 60, 45)],
             SantaRita8=[('Square', 178, 45, 12)], Tripoli72=[('Corner', 160, 62, 22)], Tripoli68=[('Street', 88, 68, 22)],
             Orbassano126=[('Corner', 110, 68, 20)])


def stand_in(block):
    """A plain ground floor, only for the picture."""
    mesh = bpy.data.meshes.new('Ground_Floor')
    n, r = len(block.ring), block.ring
    mesh.from_pydata([(*p, z) for z in (0, block.first) for p in r], [], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    obj = bpy.data.objects.new('Ground_Floor', mesh)
    mat = bpy.data.materials.new('Stand_In')
    mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.3, 0.3, 0.3, 1)
    mesh.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)


def build_all(blocks, views, qa):
    """Models, .blend files, measures and pictures of a group of blocks, or only drafts of them (see the top)."""
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    draft = Path(args[args.index('draft') + 1]) if 'draft' in args else None
    done, rows = [], {}
    for n in [n for n in blocks if n in args] or list(blocks):
        nt.reset()
        block = Block(**blocks[n])
        a = block.build()
        print(n, sum(len(f.verts) - 2 for f in a.bm.faces), 'tris, top at', round(block.top, 1), 'm,', len(a.ucx), 'UCX')
        rows[a.name] = block.row(blocks[n]['outline'])
        if not draft:
            a.export()
            done.append(a)
        a.place()
        file = 'Block_' + n
        if not draft:
            nt.save(file)
        nt.studio((0, 0, 14), (0, -60, 20), 32, sun=(48, 0, 35))
        if block.s.get('kept'):
            stand_in(block)
        for view, bearing, distance, height in views[n]:
            b = math.radians(bearing)
            x, y = block.local((block.at[0] + math.sin(b) * distance, block.at[1] - math.cos(b) * distance))
            nt.camera((0, 0, block.top * 0.5), (x, y, height), 37)
            size = (900, 600) if draft else (1280, 853)
            nt.render((draft or nt.ART / 'renders') / '{}_{}.jpg'.format(file, view), size, 10 if draft else 24)
    if not draft and len(done) == len(blocks):
        nt.write_qa(qa, done)
    print('placement', json.dumps(rows))


if __name__ == '__main__':
    build_all(BLOCKS, VIEWS, 'Blocks_Piazza_Santa_Rita')
