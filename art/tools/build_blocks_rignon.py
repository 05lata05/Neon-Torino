"""The fifteen blocks of flats in the first row around Parco Rignon (A7), made with block_kit.py.

    blender --background --python art/tools/build_blocks_rignon.py                      (files and renders, all)
    blender --background --python art/tools/build_blocks_rignon.py -- Boston96          (only that one)
    ... -- Boston96 draft C:/some/folder                                                (small render only)

Real data, OpenStreetMap: the outlines (metres [east, south] from the city's origin) and the floors.
From Google Earth, looked at only (allowed by the project owner; nothing copied or traced): the order of the bays on the sides
seen and their widths, judged by eye and then fitted to the outline (about 0.5-1 m), the railings, the colours, the roofs, the
boxes of the stairs and lifts.
Invented details (no source shows them well): heights of the storeys (3 m), depth of loggias and balconies, which shutters are
down, windows and doors of the ground floors, the north side and west end of via Piscina 39, the west ends of the blocks of
corso Siracusa, the long sides of via Filadelfia 181 and 187, the south-east sides of via Boston 92 and 96 (after their
neighbours).
Simplified: no skylights, aerials or roof garden (corso Orbassano 219-221); no panels under the windows; small steps of the
outlines are under one roof; the brown sheets on the roofs of via Boston are slates.

Prints the rows for art/placements.json and does not write them.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402, F401 (first: it makes bmesh importable)

from build_blocks_piazza_santa_rita import build_all  # noqa: E402

ORANGE, ROSE, BROWN, WHITE, GREY, CREAM = 'M_Brick_Turin', 'M_Brick_Rose', 'M_Brick_Brown', 'M_Plaster_White', 'M_Plaster_Grey', 'M_Plaster_Cream'
TILES, PAINT, CONCRETE, MAROON, SHEETS = 'M_RoofTiles_Coppi', 'M_Paint_White', 'M_Concrete_Fair', 'M_Paint_Maroon', 'M_Metal_Grey'
LOOKS = dict(w=(WHITE,), g=(GREY,), c=(CREAM,), r=(ROSE,), o=(ORANGE,), b=('M_Paint_Blue',))  # letter after the colon: wall


def bays(text):
    """'B3 W3.5:c' -> [('B', 3.0), ('W', 3.5, 'M_Plaster_Cream')]"""
    out = []
    for word in text.split():
        word, _, look = word.partition(':')
        kind = word.rstrip('0123456789.')
        out.append((kind, float(word[len(kind):]), *(LOOKS[look] if look else ())))
    return out


def sides(table, ground='flats', shops=()):
    return {k: ('shops' if k[0] in shops else ground, bays(t)) for k, t in table.items()}


# ---- via Filadelfia 215 and 207: twins in the shape of a Z, pink brick with white bands ----
BAR, WING = 'W3.6 B4 W3.4 N2.2 W3.2 B4 W3.6 W3.4 W3', 'W3.4 W2.6 BB8.2 W3.2 P2'
BANDS = dict(wall=ROSE, band=WHITE, first=3.4, rail='bars', rail_mat=PAINT, step=0.22, slab=WHITE, base=ROSE, belt=WHITE, out=0.5, deep=0.9, window=1.3,
             awning='M_Cloth_Green', awnings=0.12, roof=TILES, over=0.7, eaves=WHITE)


def z_block(name, east, south):
    at = lambda ring: [(round(x + east, 2), round(y + south, 2)) for x, y in ring]  # noqa: E731
    return dict(
        name=name, front=206, floors=6,
        outline=at([(-857.9, 168.6), (-860.5, 173.7), (-858.9, 174.6), (-861.0, 178.8), (-832.5, 193.1), (-836.8, 201.5), (-819.2, 210.4), (-815.1, 202.3),
                    (-809.8, 204.9), (-807.3, 200.0), (-809.9, 198.7), (-807.5, 194.0), (-835.2, 180.1), (-831.0, 171.9), (-848.8, 162.9), (-853.0, 171.1)]),
        style=dict(BANDS, inset=5.0, rise=2.4, doors={206: (0.42,), 26: (0.42,)},
                   roofline=at([(-863.1, 178.2), (-832.5, 193.1), (-836.8, 201.5), (-819.2, 210.4), (-815.1, 202.3), (-809.8, 204.9), (-804.9, 195.3),
                                (-835.2, 180.1), (-831.0, 171.9), (-848.8, 162.9), (-853.0, 171.1), (-858.2, 168.6)])),
        sides=sides({(206, 31.9): BAR, (26, 31): BAR, (206, 19.7): WING, (26, 19.9): WING, (206, 5.9): 'P1', (27, 5.5): 'P1', (26, 2.9): 'N1', (209, 1.8): 'P1',
                     (297, 9.4): 'P3.4 B3 P3', (116, 9.1): 'P3.4 B3 P2.7', (297, 9.2): 'P3.4 B3 P2.8', (117, 9.2): 'P3.4 B3 P2.8',
                     (297, 5.7): 'P1', (296, 4.7): 'P1', (117, 5.5): 'P1', (117, 5.3): 'P1'}))


FILADELFIA_215 = z_block('SM_Block_Filadelfia_215', 0, 0)
FILADELFIA_207 = z_block('SM_Block_Filadelfia_207', 66.3, 33.5)

# ---- via Filadelfia 205: an L in the same brick, beside the Arancera ----
FILADELFIA_205 = dict(
    name='SM_Block_Filadelfia_205', front=296, floors=6,
    outline=[(-710.4, 264.3), (-702.5, 248.3), (-677.5, 260.7), (-672.9, 251.4), (-708.9, 233.6), (-721.4, 258.9)],
    style=dict(BANDS, inset=5.0, rise=2.4, out=0.8, deep=0.6, doors={296: (0.5,), 26: (0.55,), 206: (0.3,)}),
    sides=sides({(296, 28.2): 'W3.4 B5.8 W2.5 W2.3 W2.5 B5.8 W3.6', (26, 40.1): 'P2 B5.8 W3.8 B5.4 B4.2 W3 W3.6 B5.8 N1.8 P3.6',
                 (206, 27.9): 'P1 W2 L2.8 W2 B2.8 W2.6 B2.8 W2.4 L2.8 W2 B3.4', (206, 12.3): 'P6.4 N1.5:c P4.4', (116, 17.8): 'B5.5 W3 B5.5 W3',
                 (116, 10.4): 'P4 W2.4 P4'}))

# ---- via Filadelfia 187 and 181: twins with three columns of loggias at each end; flat roof and hipped roof ----
ENDS = dict(wall=ROSE, band=WHITE, first=3.4, rail='solid', rail_mat=MAROON, slab=WHITE, base=ROSE, belt=WHITE, out=0.3, deep=1.2, window=1.3,
            awning='M_Cloth_Green', awnings=0.2, over=0.6, eaves=WHITE)
END, FLANK, STEP, BACK = 'P1 W3.4 P1.2 B4 B4 B4 P5.6', 'W3.2 B4 N2 N2 B4 W3.2 P3', 'B5.4 W3.6', 'P3 W3 N2 N2 W3 P2.5'
FILADELFIA_187 = dict(
    name='SM_Block_Filadelfia_187', front=204, floors=6,
    outline=[(-642.3, 267.3), (-645.6, 287.9), (-636.8, 290.4), (-640.6, 305.6), (-661.7, 295.9), (-657.0, 274.0), (-665.9, 272.7), (-662.9, 257.6)],
    style=dict(ENDS, roof='flat', parapet=0.35, portholes=False, doors={282: (0.5,), 99: (0.5,)},
               boxes=[(204, 0.45, 6.5, 4, 6, 2.6, WHITE), (25, 0.45, 6.5, 4, 6, 2.6, WHITE)]),
    sides=sides({(204, 23.2): END, (25, 22.8): END, (282, 22.4): FLANK, (99, 20.9): FLANK, (188, 9): STEP, (15, 9.1): STEP, (281, 15.4): BACK, (104, 15.7): BACK}))
FILADELFIA_181 = dict(
    name='SM_Block_Filadelfia_181', front=204, floors=6,
    outline=[(-597.1, 290.7), (-600.4, 310.7), (-592.0, 313.5), (-594.8, 328.8), (-616.2, 319.2), (-611.9, 297.7), (-621.2, 295.9), (-617.9, 280.5)],
    style=dict(ENDS, roof=TILES, inset=5.5, rise=2.0, doors={281: (0.5,), 99: (0.5,)}),
    sides=sides({(204, 23.5): END, (26, 23.2): END, (281, 21.9): FLANK, (99, 20.3): FLANK, (190, 9.5): STEP, (18, 8.9): STEP, (282, 15.7): BACK, (100, 15.6): BACK}))

# ---- the two slabs of corso Siracusa 123 and via Piscina 39: ten floors, balconies at the corners ----
SLAB = dict(wall=ORANGE, first=3.6, rail='bars', rail_mat=PAINT, step=0.24, slab=WHITE, base=GREY, out=0.9, deep=0.6, window=1.5, awning='M_Cloth_Green', awnings=0.1,
            roof=TILES, inset=6.2, rise=2.6, over=0.7, eaves=WHITE)
SLAB_END = 'B4.4 W3.2 W3.2 B4.4'
SIRACUSA_123_SOUTH = dict(
    name='SM_Block_Siracusa_123_South', front=181, floors=10,
    outline=[(-949.4, 309.3), (-919.2, 310.2), (-918.7, 294.5), (-926.2, 294.3), (-926.2, 295.8), (-949.0, 295.1)],
    style=dict(SLAB, doors={1: (0.5,)}, roofline=[(-949.4, 309.3), (-919.2, 310.2), (-918.7, 295.0), (-949.0, 294.3)],
               boxes=[(181, f, 3.4, 3.4, 5.6, 3.9, CONCRETE) for f in (0.35, 0.68)]),
    sides=sides({(181, 30.2): 'B4.2 W3.4 W3.4 B3 B3 W3.4 W3.4 B4.6', (91, 15.7): SLAB_END, (271, 14.2): SLAB_END, (1, 7.5): 'B7.5', (270, 1.5): 'P1',
                 (1, 22.8): 'N2.6:c B5 B5 N2.6:c B6.4'}))
SIRACUSA_123 = dict(
    name='SM_Block_Siracusa_123', front=182, floors=10,
    outline=[(-948.3, 264.7), (-925.1, 265.8), (-925.2, 267.2), (-915.1, 267.7), (-914.3, 251.3), (-947.5, 249.7)],
    style=dict(SLAB, doors={2: (0.5,)}, roofline=[(-948.3, 265.4), (-915.1, 267.0), (-914.3, 251.3), (-947.5, 249.7)]),
    sides=sides({(182, 23.2): 'B7:c N2.7:c BB6.6:c B6.6:c', (182, 10.1): 'N2.6:c B5.4:c P2', (274, 1.4): 'P1', (92, 16.4): SLAB_END, (273, 15): SLAB_END,
                 (2, 33.2): 'B4.4 W3.7 W3.7 B3 B3 W3.7 W3.7 B4.4'}))
PISCINA_39 = dict(
    name='SM_Block_Piscina_39', front=182, floors=10, outline=[(-950.9, 343.3), (-918.6, 344.9), (-919.4, 361.5), (-951.8, 359.9)],
    style=dict(SLAB, roof=SHEETS, rail='solid', rail_mat=PAINT, out=0.5, base=WHITE, doors={182: (0.5,), 2: (0.5,)},
               boxes=[(182, f, 4, 3.6, 6, 3.7, CONCRETE) for f in (0.33, 0.68)]),
    sides=sides({(182, 32.4): 'B3:w W2.6 W3.5:w W2.6 L3.1:w L3.1:w W2.6 W3.5:w W2.6 B3:w', (2, 32.3): 'B4:w W3.6 L4:w P0.6:w W3.6 W3.6 P0.6:w L4:w W3.6 B4:w',
                 (92, 16.6): 'B4.4:w W4.8 B6:w P0.6:w', (273, 16.6): 'B4.4:w W4.8 B6:w P0.6:w'}))

# ---- corso Siracusa 115-117: columns of dark red balconies between grey ribs ----
THREE, FOUR = 'P0.4:g B3.4 B3.4 B3.4 P0.4:g', 'P0.4:g B3.4 B3.4 P0.3:g B3.4 B3.4 P0.4:g'
SIRACUSA_115 = dict(
    name='SM_Block_Siracusa_115', front=191, floors=10, budget=170000,
    outline=[(-967.1, 189.6), (-968.1, 209.0), (-904.1, 221.9), (-901.2, 205.5), (-953.1, 194.9), (-953.2, 189.6)],
    style=dict(SLAB, rail='solid', rail_mat=MAROON, slab=CONCRETE, out=0.8, deep=0.7, inset=6.0, rise=2.4, doors={191: (0.28, 0.72)},
               boxes=[(11, f, 4, 4, 2, 3.4, CONCRETE) for f in (0.18, 0.48, 0.85)]),
    sides=sides({(191, 65.3): f'W6.8 {THREE} N2 W3 N2 {FOUR} N2 W3 N2 {THREE} N2 W3.2 B4.4', (100, 16.7): 'P4 B4 W3.4 B4.6', (88, 5.3): 'P1:w',
                 (11, 53): 'L7.4:w N2.4:w L7:w W3:w L5.6:w W3:w L7:w N2.4:w L7:w W4:w L4.4:w', (272, 19.4): 'W4 B3.8 W4 B3.8 W3.8', (0, 13.9): 'W4:w W4:w W4:w'},
                shops=(191, 272)))

# ---- via Boston 92, 96, 102 and 108: four long blocks that turn at both ends, dark brick, stairs between pale grids ----
STAIRS, GROUP = 'T0.8 P1.7 T0.8', 'B3.1 B3.1 B3.1 W3.3 W3.3'
PARK_END, SOUTH_END = 'B5.4 P1.6 W3 P7', 'P1.4 W3 P6'


def boston(number, outline, lengths, west, east, boxes):
    """lengths: {bearing of the side: (bearing, length)} for the short ones, in the order park end, corner, return, south ends."""
    park, corner, back, south_west, cut, south, flank, turn, long_west, long_east = lengths
    return dict(
        name=f'SM_Block_Boston_{number}', front=round(park[0]), floors=8, budget=170000, outline=outline,
        style=dict(wall=ROSE, first=3.4, rail='bars', rail_mat='M_Metal_DarkGreen', step=0.22, slab=CONCRETE, base=ROSE, belt=CONCRETE, out=0.2, deep=1.1, window=1.3,
                   awning='M_Cloth_Green', awnings=0.15, roof='M_Roof_Slates', inset=4.6, rise=2.0, over=0.7, doors={282: (0.3, 0.7), 102: (0.25, 0.7)},
                   boxes=[(282, f, 3.4, 3.4, 4.4, 3.3, CONCRETE) for f in boxes]),
        sides=sides({park: PARK_END, corner: 'P5 W3 P5', back: 'W3.6 P4.4', south_west: 'B6.6 P1', cut: 'P1', south: SOUTH_END, flank: 'B3.4 P9', turn: 'W3.5 P4',
                     long_west: west, long_east: east}))


BOSTON_108 = boston(
    108, [(-888.5, 353.4), (-895.6, 364.1), (-888.7, 370.4), (-901.5, 429.2), (-894.2, 432.9), (-892.8, 431.7), (-883.4, 436.2), (-880.0, 424.4), (-886.4, 421.5), (-874.2, 364.5)],
    [(37, 18.1), (303, 12.8), (222, 9.3), (206, 8.2), (139, 1.8), (205, 10.4), (106, 12.3), (24, 7), (282, 60.2), (102, 58.3)],
    f'{GROUP} {GROUP} {GROUP} W3.5 P7', f'B4.4 {STAIRS} B4.4 W3 B4.4 {STAIRS} B4.4 W3.4 B4.4 {STAIRS} B4.4 W3.6 P5', (0.2, 0.5, 0.8))
BOSTON_102 = boston(
    102, [(-860.0, 390.4), (-853.6, 395.1), (-865.0, 447.5), (-858.2, 450.5), (-856.8, 449.9), (-848.2, 454.0), (-842.4, 443.3), (-850.3, 439.1), (-839.1, 388.8), (-852.8, 379.1)],
    [(35, 16.8), (302, 13.4), (216, 7.9), (203, 7.4), (156, 1.5), (205, 9.5), (118, 12.2), (27, 8.9), (282, 53.6), (102, 51.5)],
    f'{GROUP} {GROUP} {GROUP} P5', f'B4.8 {STAIRS} B4.4 W3.5 W3.5 B4.6 {STAIRS} B5 W3.8 P6', (0.2, 0.5, 0.8))
BOSTON_96 = boston(
    96, [(-810.2, 471.6), (-805.3, 462.1), (-813.4, 457.9), (-803.3, 414.1), (-818.2, 403.5), (-825.1, 414.8), (-817.7, 420.1), (-828.1, 466.0), (-821.7, 469.1), (-819.6, 467.6)],
    [(35, 18.3), (301, 13.2), (215, 9.1), (205, 7.1), (144, 2.6), (203, 10.2), (117, 10.7), (27, 9.1), (282, 47.1), (102, 44.9)],
    f'{GROUP} {GROUP} B3.1 B3.1 W3.4 P5.5', f'B4.6 {STAIRS} B4.4 W3.4 W3.4 B4.4 {STAIRS} B4.6 W3.4 P4', (0.3, 0.7))
BOSTON_92 = boston(
    92, [(-789.8, 440.2), (-783.2, 444.9), (-791.8, 483.2), (-784.6, 486.8), (-782.8, 485.5), (-775.4, 489.1), (-768.7, 478.1), (-776.3, 474.1), (-768.6, 438.3), (-782.5, 428.6)],
    [(34, 16.9), (302, 13.7), (215, 8.1), (206, 8), (144, 2.2), (205, 8.3), (121, 12.9), (27, 8.6), (282, 39.3), (102, 36.6)],
    f'{GROUP} {GROUP} P6.5', f'B4.2 {STAIRS} B4.2 W3.2 B4.2 {STAIRS} B4.2 P3.4', (0.3, 0.7))

# ---- corso Orbassano 227: dark brick behind long balconies, gabled ----
ORBASSANO_227 = dict(
    name='SM_Block_Orbassano_227', front=324, floors=10, budget=170000,
    outline=[(-680.5, 537.2), (-695.4, 530.0), (-689.3, 516.9), (-639.6, 480.8), (-630.1, 494.8), (-676.0, 527.3)],
    style=dict(wall=BROWN, first=3.8, rail='solid', rail_mat=MAROON, slab=CONCRETE, shaft=BROWN, shaft_depth=0.9, base=GREY, out=1.1, deep=0.5, window=1.4,
               awning='M_Cloth_Beige', awnings=0.25, roof=TILES, inset=7.0, rise=2.6, over=0.6, gables=(205, 55), eaves=WHITE, doors={324: (0.25, 0.72)}),
    sides=sides({(324, 61.5): 'B5.4 B5.4 W3 B5.4 B5.4 W3 B5.4 B5.4 W3 B5.4 B5.4 W3 B5', (294, 14.5): 'B5.4 B5.4 W3', (205, 16.5): 'P1', (55, 16.9): 'P1',
                 (144, 56.2): 'B5.2 B5.2 B5.2 N1.8 C2 N1.8 B5.2 B5.2 B5.2 N1.8 C2 N1.8 B5.2 B5.2 P0.8', (114, 10.9): 'B5 B5'}, shops=(324,)))

# ---- corso Orbassano 219-221: white balconies, blue strips between brick piers, flat roof ----
HALF = 'B7.4:w P1.3 W2.8:b P1.3 B7.2:w'
ORBASSANO_219 = dict(
    name='SM_Block_Orbassano_219', front=324, floors=11, budget=170000, outline=[(-620.0, 491.6), (-629.8, 477.7), (-596.0, 454.3), (-586.4, 467.9)],
    style=dict(wall=ROSE, first=3.6, rail='solid', rail_mat=PAINT, slab=WHITE, base=GREY, out=1.1, deep=0.6, window=1.4, awning='M_Cloth_Green', awnings=0.15,
               roof='flat', parapet=0.9, portholes=False, over=0.3, doors={324: (0.5,), 144: (0.5,)},
               boxes=[(144, f, 5, 5, 3.5, 3.0, CONCRETE) for f in (0.25, 0.75)]),
    sides=sides({(324, 41.1): f'{HALF} P0.5:w {HALF}', (144, 41.1): 'B5.4:w N2:w N2:w W3:w B5.6:w P0.4:w B5.6:w W3:w N2:w N2:w B5.4:w',
                 (54, 16.6): 'P5 W3 P3 W3 P3', (234, 17): 'P3 W3 P3 W3 P5'}, shops=(324,)))

BLOCKS = dict(Filadelfia215=FILADELFIA_215, Filadelfia207=FILADELFIA_207, Filadelfia205=FILADELFIA_205, Filadelfia187=FILADELFIA_187,
              Filadelfia181=FILADELFIA_181, Siracusa123South=SIRACUSA_123_SOUTH, Siracusa123=SIRACUSA_123, Piscina39=PISCINA_39, Siracusa115=SIRACUSA_115,
              Boston108=BOSTON_108, Boston102=BOSTON_102, Boston96=BOSTON_96, Boston92=BOSTON_92, Orbassano227=ORBASSANO_227, Orbassano219=ORBASSANO_219)
# name -> [(picture, bearing from the block to the camera, distance, height)]
VIEWS = dict(Filadelfia215=[('Park', 190, 85, 30)], Filadelfia207=[('Street', 40, 85, 30)], Filadelfia205=[('Street', 318, 82, 28), ('Court', 165, 80, 34)],
             Filadelfia187=[('Park', 225, 68, 30)], Filadelfia181=[('Street', 50, 68, 30)], Siracusa123South=[('Park', 150, 88, 28)],
             Siracusa123=[('Street', 30, 88, 28), ('Court', 150, 88, 30)], Piscina39=[('Court', 155, 88, 28)], Siracusa115=[('Court', 170, 115, 30), ('Back', 30, 115, 36)],
             Boston108=[('West', 315, 105, 34)], Boston102=[('East', 72, 100, 34)], Boston96=[('Park', 340, 95, 34)], Boston92=[('South', 165, 85, 34)],
             Orbassano227=[('Corso', 300, 105, 28), ('Court', 165, 105, 34)], Orbassano219=[('Corso', 345, 92, 30), ('Court', 165, 92, 34)])

if __name__ == '__main__':
    build_all(BLOCKS, VIEWS, 'Blocks_Rignon')
