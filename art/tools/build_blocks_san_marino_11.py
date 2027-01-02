"""The four buildings around via San Marino 11 (A7), made with block_kit.py.

    blender --background --python art/tools/build_blocks_san_marino_11.py                      (files and renders, all)
    blender --background --python art/tools/build_blocks_san_marino_11.py -- SanMarino21       (only that one)
    ... -- SanMarino21 draft C:/some/folder                                                    (small render only)

Real data, OpenStreetMap: the outlines (metres [east, south] from the city's origin).
From Google Earth, looked at only (allowed by the project owner; nothing copied or traced): the number of floors, the order of
the bays on each side and their widths, judged by eye and then fitted to the outline (about 0.5-1 m), the railings, the colours,
the roofs and the boxes on them. The floors seen are one less than the levels of OpenStreetMap on via San Marino 3-5, 11 bis-21 and
corso Unione Sovietica 244-246: the model has those seen.
Invented details (no source shows them well): heights of the storeys (3 m), depth of loggias and balconies, which shutters are
down, windows and doors of the ground floors, the south-east end of via San Marino 11 bis-21 (a copy of the other one), the
inner sides of via San Marino 30 in part.
Simplified: the two set-back floors of via San Marino 3-5 are deep loggias; the low link between it and the corner block is not in
the map and is not modelled; via San Marino 30 lacks its ramps, the fire escape and the low rooms behind.

Corso Unione Sovietica 244-246 has no ground floor: it stands on the one of the exporter, whose shop one can enter
(`keepsGround` in art/placements.json). The renders show a plain grey block in its place.

Prints the rows for art/placements.json and does not write them.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402, F401 (first: it makes bmesh importable)

from build_blocks_piazza_santa_rita import build_all  # noqa: E402

BRICK, ROSE, WHITE, GREY, CREAM = 'M_Brick_Turin', 'M_Brick_Rose', 'M_Plaster_White', 'M_Plaster_Grey', 'M_Plaster_Cream'
SAND, TILES, PAINT, CONCRETE = 'M_Plaster_Sand', 'M_RoofTiles_Coppi', 'M_Paint_White', 'M_Concrete_Fair'
# letter after the colon: wall material and the style of that bay alone
LOOKS = dict(w=(WHITE,), g=(GREY,), c=(CREAM,), r=(BRICK,),
             u=(CREAM, dict(rail_mat='M_Paint_Sky')),  # pale blue railings
             m=(BRICK, dict(rail='solid', rail_mat='M_Paint_Maroon', slab=CONCRETE)),
             f=(BRICK, dict(rail='solid', rail_mat=PAINT)),
             s=(BRICK, dict(strip=GREY)),
             x=(WHITE, dict(rail='solid', rail_mat='M_Paint_Maroon')))


def bays(text):
    """'B3 W3.5:c' -> [('B', 3.0), ('W', 3.5, 'M_Plaster_Cream')]"""
    out = []
    for word in text.split():
        word, _, look = word.partition(':')
        kind = word.rstrip('0123456789.')
        out.append((kind, float(word[len(kind):]), *(LOOKS[look] if look else ())))
    return out


# ---- via San Marino 11 bis-21: six wide loggias on the street, stairs behind slats and red parapets on the court ----
END_21 = 'P5.6:g N3.2:w P5.7:g'
SAN_MARINO_21 = dict(
    name='SM_Block_San_Marino_21', front=39, floors=7,
    outline=[(12.2, 1118.8), (21.3, 1107.5), (69.2, 1146.5), (60.6, 1157.8)],
    style=dict(wall=WHITE, first=3.8, rail='solid', rail_mat=CONCRETE, slab=CONCRETE, base=CREAM, deep=0.9, out=0.5, roof=TILES, inset=6.7, rise=2.6, over=0.8,
               eaves=WHITE, slats='M_Leather_Brown', gates=(1, 1, 0), awning='M_Cloth_Beige', awnings=0.1,
               boxes=[(218, f, 3.4, 4.2, 0.2, 2.5, 'M_Panel_Dark') for f in (0.16, 0.5, 0.84)]),
    sides={(39, 61.8): ('garages', bays('P0.4 L9.8 P0.4 L9.8 P0.4 L9.8 P0.4 L9.8 P0.4 L9.8 P0.4 L9.8 P0.4')),
           (218, 62.2): ('flats', bays('B6:x N2 H2.8 N2 B5.4:x B8:x N2 H2.8 N2 B8.4:x B5.4:x N2 H2.8 N2 B5.4:x')),
           (308, 14.5): ('flats', bays(END_21)), (127, 14.2): ('flats', bays(END_21))})

# ---- via San Marino 3-5: two white floors, brick between white loggias, two floors set back under the roof ----
SAN_MARINO_5 = dict(
    name='SM_Block_San_Marino_5', front=38, floors=8,
    outline=[(125.0, 1193.0), (150.1, 1212.7), (143.8, 1220.4), (118.1, 1201.3)],
    style=dict(wall=WHITE, first=3.4, rail='bars', rail_mat=PAINT, step=0.2, slab=WHITE, base=WHITE, shaft=SAND, shaft_depth=0.35, deep=0.7, out=0.7,
               window=1.3, roof=TILES, inset=4.8, rise=2.0, over=0.6, doors={38: (0.5,)},
               rows={38: {0: bays('W2.7 WW8 W3 W3 W3 WW8 W4'), 5: bays('L10.6 P0.2 L10.6 P0.2 L10.6'), 6: bays('L10.6 P0.2 L10.6 P0.2 L10.6')}}),
    sides={(38, 31.9): ('flats', bays('L2.7 WW8:r P0.25 L4.3 P0.2 L4.3 P0.25 WW8:r L4.2')),
           (216, 32): ('flats', bays('B5.4 CW2.5 B4.6 B4.6 CW2.5 B6 N2 B4.6')),
           (129, 9.9): ('flats', bays('P1:g')), (309, 10.8): ('flats', bays('P1'))})

# ---- corso Unione Sovietica 244-246: a pale half with pale blue railings, a brick half with a wall of loggias ----
PALE = 'G8:u WW6.5:c B7:u WW6.5:c B6.7:u WW7:c B3:u'
LOGGIAS = 'P0.7:r L5.6:m P0.3:w L5.6:m P0.3:w L5.6:m P0.3:w L5.6:m P0.3:w L5.6:m P0.3:w L5.6:m P1:r'
UNIONE_SOVIETICA_244 = dict(
    name='SM_Block_Unione_Sovietica_244', front=128, floors=10, budget=170000,
    outline=[(97.6, 1285.6), (91.0, 1297.6), (105.3, 1305.5), (160.4, 1237.2), (170.8, 1224.3), (157.3, 1213.8), (101.1, 1287.2)],
    style=dict(wall=GREY, kept='Facade_Block_Grey', first=4.0, rail='bars', rail_mat=PAINT, step=0.24, slab=WHITE, out=1.0, deep=0.5, window=1.4,
               slats='M_Glass_Dark', awning='M_Cloth_Beige', awnings=0.12, roof=TILES, inset=6.3, rise=2.8, over=0.8, rest=lambda size: ('flats', bays('P1:c'))),
    sides={(128, 104.4): ('', bays(f'{PALE} {LOGGIAS} L4.4:f P0.5:w W3.4:s W3.4:s W3.4:s L6.5:f')),
           (37, 17.1): ('', bays('L4.6:f P0.25:w L4.6:f W3.8:r W3.8:r')), (208, 16.3): ('', bays('B1.9:u W3.6:c W3.4:c W3.2:c G4.2:u')),
           (307, 92.4): ('', bays('B8 N2.5:w W3.5:w N2:w H4.6:w N2:w B5.5 B5.5 N3:w H5:w B3.5 N1.6 W3.5 B8 D2.6 B8 W3.5 B8 B3'))})

# ---- via San Marino 30: pink brick, long open galleries in the middle of the front, two wings behind ----
WING = 'W4 W4 W4 W4 W4 W4 W4 W4'
SAN_MARINO_30 = dict(
    name='SM_Block_San_Marino_30', front=217, floors=7,
    outline=[(16.5, 1013.1), (28.6, 1022.5), (17.2, 1037.3), (23.7, 1042.3), (27.5, 1037.4), (43.0, 1049.5), (38.8, 1054.9), (45.9, 1060.4),
             (56.2, 1047.1), (66.0, 1054.7), (47.1, 1078.9), (22.4, 1059.8), (-4.0, 1039.4)],
    style=dict(wall=ROSE, first=4.2, rail='bars', rail_mat=PAINT, step=0.22, slab=WHITE, base=ROSE, belt=WHITE, shaft='M_Metal_Grey', shaft_depth=1.2,
               window=1.4, roof=TILES, inset=5.0, rise=2.2, over=0.9, eaves='M_Plaster_Grey', doors={218: (0.5,)}, rest=lambda size: ('flats', bays(WING[:int(size / 3.2) * 3] or 'P1'))),
    sides={(217, 64.6): ('flats', bays('W4.4 W4.4 W4.6 P0.3:w L12:c L12.4:c L12:c P0.3:w W4.6 W4.4 W4.4')),
           (37, 15.3): ('flats', bays('P5.6 H3.4 P6.2')), (37, 12.4): ('flats', bays('P1')), (37, 19.7): ('flats', bays('W3.8 W3.8 CW3.6 P7'))})

BLOCKS = dict(SanMarino21=SAN_MARINO_21, SanMarino5=SAN_MARINO_5, UnioneSovietica244=UNIONE_SOVIETICA_244, SanMarino30=SAN_MARINO_30)
# name -> [(picture, bearing from the block to the camera, distance, height)]
VIEWS = dict(SanMarino21=[('Street', 20, 92, 20), ('Court', 235, 92, 26)], SanMarino5=[('Street', 25, 62, 20), ('Garden', 232, 62, 26)],
             UnioneSovietica244=[('Corso', 105, 135, 26), ('Garden', 300, 135, 34)], SanMarino30=[('Street', 205, 100, 22), ('Back', 30, 100, 40)])

if __name__ == '__main__':
    build_all(BLOCKS, VIEWS, 'Blocks_San_Marino_11')
