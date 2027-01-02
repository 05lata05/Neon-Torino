"""The five blocks of flats around Giardino Tina Anselmi (A7), made with block_kit.py.

    blender --background --python art/tools/build_blocks_tina_anselmi.py                      (files and renders, all)
    blender --background --python art/tools/build_blocks_tina_anselmi.py -- SanMarino119      (only that block)
    ... -- SanMarino119 draft C:/some/folder                                                  (small render only)

Real data, OpenStreetMap: the outlines (metres [east, south] from the city's origin), the levels, the hipped roofs.
From Google Earth, looked at only (allowed by the project owner; nothing copied or traced): the order of the bays on each side
and their widths, judged by eye and then fitted to the outline (about 0.5-1 m), the kind of railings, the colours, the awnings'
colours, the boxes on the roofs, the blank ends, the pillars at the ground floor of via San Marino 119-121 and 129.
Invented details (no source shows them well): heights of the storeys (3 m, ground floor 3.2-3.6 m), depth of loggias and
balconies, which shutters are down and where the awnings are (random, always the same), the walls behind the pillars, windows and
doors of the ground floors, the sides listed as "guess" below. No shop name is written.
Simplified: on Condominio Pitagora the small steps of the fronts are flat, its yellowish railings are wood-coloured panels.
The blocks cannot be entered; one can walk under the two that stand on pillars, as far as the wall behind.

Prints the rows for art/placements.json and does not write them.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402, F401 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from block_kit import Block  # noqa: E402

BRICK, ROSE, WHITE, CONCRETE = 'M_Brick_Turin', 'M_Brick_Rose', 'M_Plaster_White', 'M_Concrete_Stadium'
TILES, SHEETS = 'M_RoofTiles_Coppi', 'M_Metal_Grey'


def bays(text):
    """'B8 W5' -> [('B', 8.0), ('W', 5.0)]"""
    out = []
    for word in text.split():
        kind = word.rstrip('0123456789.')
        out.append((kind, float(word[len(kind):])))
    return out


def mirrored(text):
    return ' '.join(text.split()[::-1])


# ---- via San Marino 119-121: pinkish brick, blank ends, long pale railings, roof of white sheets ----
SIDE_119 = bays('B8.1 WW10 BB16.4 WW9.7 B8.4')
SAN_MARINO_119 = dict(
    name='SM_Block_San_Marino_119', front=116, floors=11,
    outline=[(-762.4, 738.6), (-775.8, 732.1), (-752.8, 684.8), (-739.4, 691.3)],
    style=dict(wall=ROSE, first=3.2, open=2.2, base=CONCRETE, rail='bars', rail_mat='M_Paint_Silver', step=0.2, slab=WHITE,
               window=1.6, roof='M_Paint_Silver', inset=6.6, rise=1.9, over=1.1, eaves=WHITE,
               boxes=[(116, 0.25, 5, 3.4, 4, 3.0, 'M_Plaster_Grey'), (116, 0.75, 5, 3.4, 4, 3.0, 'M_Plaster_Grey')]),
    sides={(116, 52.6): ('open', SIDE_119), (296, 52.6): ('open', SIDE_119), (26, 15): ('open', bays('P1')), (206, 15): ('open', bays('P1'))})

# ---- via San Marino 129: red brick with pale bands, stairs behind glazed strips, red awnings, tiles ----
SAN_MARINO_129 = dict(
    name='SM_Block_San_Marino_129', front=116, floors=11,
    outline=[(-783.1, 669.7), (-805.7, 717.2), (-819.5, 710.7), (-796.9, 663.2)],
    style=dict(wall=BRICK, first=3.2, open=2.2, base='M_Luserna_Stone', band=WHITE, rail='bars', rail_mat='M_Paint_Silver', step=0.2,
               slab=WHITE, shaft=WHITE, shaft_depth=0.25, awning='M_Cloth_Red', awnings=0.33,
               roof=TILES, inset=6.4, rise=3.0, over=1.1,
               boxes=[(116, f, 4, 7, -0.6, 2.6, 'M_Panel_Dark') for f in (0.21, 0.52, 0.8)]),
    sides={(116, 52.6): ('open', bays('B10 T2 B6 W2.9 B4 C0.7 T1.9 C0.8 B4 W2.6 B6.3 T2.2 B9.5')),
           (296, 52.6): ('open', bays('B5.9 W4.8 B5.9 W4.6 BB10.2 W4.6 B5.9 W4.8 B5.9')),
           (26, 15): ('open', bays('P2 W3 P5 W3 P2')), (206, 15): ('open', bays('P2 W3 P5 W3 P2'))})

# ---- via Buenos Aires 112-116: orange brick and white balusters on the street, white shafts towards the garden ----
GARDEN_112 = bays('L8 CW3.5 D1.3 L5.8 L5.7 CW2.5 D1.2 CW2.7 L5.8 L5.8 D1.5 CW2.3 L9.3 CW2.5 D1.5 CW2 L5.8 L5.8 CW2.5 D1.4 L7.4')
BUENOS_AIRES_112 = dict(
    name='SM_Block_Buenos_Aires_112', front=208, floors=10, budget=170000,
    outline=[(-805.7, 829.6), (-825.4, 821.0), (-890.0, 786.0), (-902.4, 775.8), (-892.1, 763.3), (-884.7, 769.4), (-798.4, 815.5)],
    style=dict(wall=BRICK, first=3.8, storey=3.0, rail='bars', rail_mat='M_Paint_White', step=0.24, bar=0.03, slab=WHITE, shaft=WHITE,
               base='M_Luserna_Stone', awning='M_Cloth_Wine', awnings=0.15, roof=TILES, inset=6.9, rise=3.0, over=1.0,
               doors={208: (0.17, 0.48, 0.83), 204: (0.4,)},
               boxes=[(28, f, 5.5, 5, 0.3, 2.3, 'M_Plaster_Grey') for f in (0.13, 0.4, 0.62, 0.85)]),
    sides={(208, 73.5): ('shops', bays('B6 W2.6 BB10.7 WW3.4 BB14.8 WW7.4 B9.3 WW6.9 B9.3 WW3')),
           (204, 21.5): ('shops', bays('BB13.6 W2.6 B5')), (219, 16.1): ('shops', bays('P2 B12 P2')), (309, 16.2): ('flats', bays('P12 N2 P2')),
           (39, 9.6): ('flats', bays('L8 P1.6')), (28, 97.8): ('flats', GARDEN_112),
           (117, 16): ('flats', bays('P6 N2 P8'))})  # guess: the last two sides' ends

# ---- via Buenos Aires 106: dark brick piers with strips of shutters, balconies of framed white panels ----
WEST_106 = 'B6 S4 BWB12.5 S4 B3.8 S4 B3.8 S4 B8 S4 B3.8 S4 BWB12.5 S4 B8.5'
EAST_106 = 'B7 CW2.6 B6.5 CW2.6 B3.6 S5 B3.6 CW2.8 B3.6 S5 B3.6 CW2.8 BWB12.5 CW2.6 B3.6 S5 B3.6 CW2.6 B7'
BUENOS_AIRES_106 = dict(
    name='SM_Block_Buenos_Aires_106', front=297, floors=10, budget=170000,
    outline=[(-711.1, 776.1), (-752.1, 856.1), (-767.6, 848.2), (-726.6, 768.1)],
    style=dict(wall=BRICK, first=3.4, rail='panels', rail_mat='M_Metal_Grey', slab=WHITE, shaft=WHITE, shaft_depth=0.3, base='M_Plaster_Grey',
               out=1.2, roof=TILES, inset=7.6, rise=2.6, over=1.2, eaves=WHITE, doors={297: (0.16, 0.5, 0.84), 117: (0.3, 0.7)}),
    sides={(297, 90): ('garages', bays(WEST_106)), (117, 90): ('flats', bays(EAST_106)),
           (27, 17.4): ('garages', bays('B6.3 S4.6 B6.3')), (207, 17.4): ('garages', bays('B6.3 S4.6 B6.3'))})


# ---- Condominio Pitagora: brick panels in a concrete frame, grey shafts, blue awnings, pierced parapet ----
def pitagora(bearing, size):
    """Bays by the length of the side; the order of the kinds is real, where each unit begins is a guess."""
    wing = abs(bearing - 116) < 4 and size > 40
    if wing:
        return 'flats', bays('P0.8 L5.6 P0.7 L5.6 P0.7 L5.6 P0.7 L5.6 P0.7 L5.6 P0.7 L5.6 P0.7 L5.6 P0.7 L5.6 P0.8')
    if abs(bearing - 208) < 8 and 12 < size < 15:
        return 'flats', bays('P2.5 L4 P6')  # the end of the wing, on the garden
    if abs(bearing - 124) < 4 and size < 13:
        return 'flats', bays('W3 P6 W2.4')
    unit = bays('C1.2 B3.2 W2.8 N1.8 C0.6 N1.8 W2.8 B3.2') if not 20 < bearing < 200 else bays('B3.4 W2.8 T1.6 W2.8 B3.4 P0.8')
    if size < 7:
        return 'flats', bays('W3')
    if size < 15:
        return 'flats', bays('B3.2 W2.8 N1.8 B3.2')
    n = max(1, round(size / sum(b[1] for b in unit)))
    return 'flats', unit * n + ([('C', 1.2)] if unit[0][0] == 'C' else [])


PITAGORA = dict(
    name='SM_Block_Pitagora', front=271, floors=10, budget=260000,
    outline=[(-902.1, 755.9), (-908.4, 765.4), (-935.6, 744.5), (-940.3, 735.5), (-939.8, 694.6), (-933.9, 683.6), (-880.8, 648.0),
             (-862.3, 645.5), (-847.0, 652.0), (-841.6, 640.9), (-828.6, 647.1), (-851.6, 695.3), (-863.3, 689.0), (-852.7, 664.6),
             (-864.1, 659.7), (-873.6, 661.1), (-922.2, 695.0), (-924.9, 700.0), (-925.9, 731.9), (-922.2, 740.0)],
    style=dict(wall=BRICK, first=3.6, band='M_Concrete_Fair', rail='solid', rail_mat='M_Wood_Bench', slab='M_Concrete_Fair', shaft='M_Concrete_Fair',
               awning='M_Paint_Blue', awnings=0.2, base=BRICK, roof='flat', over=0.6, parapet=0.9, deep=0.6, out=0.9),
    sides=pitagora)

BLOCKS = dict(SanMarino119=SAN_MARINO_119, SanMarino129=SAN_MARINO_129, BuenosAires112=BUENOS_AIRES_112, BuenosAires106=BUENOS_AIRES_106,
              Pitagora=PITAGORA)
# name -> [(picture, bearing from the block to the camera, distance, height)]
VIEWS = dict(SanMarino119=[('Street', 125, 75, 24), ('Garden', 240, 75, 24)], SanMarino129=[('Street', 105, 75, 24), ('Garden', 250, 75, 24)],
             BuenosAires112=[('Street', 225, 105, 24), ('Garden', 15, 105, 24)], BuenosAires106=[('Street', 315, 105, 24), ('East', 95, 105, 24)],
             Pitagora=[('Square', 262, 130, 30), ('Courtyard', 118, 150, 45)])


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    draft = Path(args[args.index('draft') + 1]) if 'draft' in args else None
    done, rows = [], {}
    for n in [n for n in BLOCKS if n in args] or list(BLOCKS):
        nt.reset()
        block = Block(**BLOCKS[n])
        a = block.build()
        print(n, sum(len(f.verts) - 2 for f in a.bm.faces), 'tris, top at', round(block.top, 1), 'm,', len(a.ucx), 'UCX')
        rows[a.name] = block.row(BLOCKS[n]['outline'])
        if not draft:
            a.export()
            done.append(a)
        a.place()
        file = 'Block_' + n
        if not draft:
            nt.save(file)
        nt.studio((0, 0, 14), (0, -60, 20), 32, sun=(48, 0, 35))
        for view, bearing, distance, height in VIEWS[n]:
            b = math.radians(bearing)
            x, y = block.local((block.at[0] + math.sin(b) * distance, block.at[1] - math.cos(b) * distance))
            nt.camera((0, 0, block.top * 0.45), (x, y, height), 30)
            size = (900, 600) if draft else (1280, 853)
            nt.render((draft or nt.ART / 'renders') / '{}_{}.jpg'.format(file, view), size, 10 if draft else 24)
    if not draft and len(done) == len(BLOCKS):
        nt.write_qa('Blocks_Tina_Anselmi', done)
    print('placement', json.dumps(rows))


if __name__ == '__main__':
    main()
