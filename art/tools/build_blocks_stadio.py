"""The ten buildings of corso Giovanni Agnelli that face the stadium (A7), made with block_kit.py.

    blender --background --python art/tools/build_blocks_stadio.py                      (files and renders, all)
    blender --background --python art/tools/build_blocks_stadio.py -- Agnelli2          (only that one)
    ... -- Agnelli2 draft C:/some/folder                                                (small render only)

Real data, OpenStreetMap: the outlines (metres [east, south] from the city's origin), which walls are shared.
From Google Earth, looked at only (allowed by the project owner; nothing copied or traced): the number of floors, the order of
the bays on each side and their widths, judged by eye and then fitted to the outline (about 0.5-1 m), the railings, the colours,
the roofs, the boxes of the stairs. Corso Agnelli 6 has 6 floors there and 7 levels in OpenStreetMap: the model has those seen.
Invented details (no source shows them well): heights of the storeys, depth of loggias and balconies, which shutters are down,
and the two or three lowest floors of every front on the corso, which the trees hide.
Simplified: no dormers, skylights, aerials or brown panels under the windows; round balconies have straight sides; the small
notch behind corso Agnelli 2 is under the roof.

Corso Agnelli 26-34 has a lower wing on via Filadelfia, which is a model of its own (Filadelfia106).
Corso Agnelli 2, 18 and 20-26 have no ground floor: they stand on the one of the exporter, with its shops (`keepsGround` in
art/placements.json). The renders show a plain grey block in its place.

Prints the rows for art/placements.json and does not write them.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402, F401 (first: it makes bmesh importable)

from build_blocks_piazza_santa_rita import build_all  # noqa: E402

ROSE, BROWN, WHITE, GREY, CREAM = 'M_Brick_Rose', 'M_Brick_Brown', 'M_Plaster_White', 'M_Plaster_Grey', 'M_Plaster_Cream'
SAND, OCHRE, TILES, PAINT, CONCRETE = 'M_Plaster_Sand', 'M_Plaster_Ochre', 'M_RoofTiles_Coppi', 'M_Paint_White', 'M_Concrete_Fair'
# letter after the colon: wall material and the style of that bay alone
LOOKS = dict(w=(WHITE,), g=(GREY,), c=(CREAM,), r=(ROSE,), b=(BROWN,), s=(SAND,), o=(OCHRE,), f=(CONCRETE,), m=('M_Paint_Maroon',), t=('M_Travertine',),
             p=('M_Travertine', dict(strip=WHITE)), q=(SAND, dict(strip=WHITE)),  # windows joined by a white strip
             v=(GREY, dict(rail='solid', rail_mat=PAINT)))


def bays(text):
    """'B3 W3.5:c' -> [('B', 3.0), ('W', 3.5, 'M_Plaster_Cream')]"""
    out = []
    for word in text.split():
        word, _, look = word.partition(':')
        kind = word.rstrip('0123456789.')
        out.append((kind, float(word[len(kind):]), *(LOOKS[look] if look else ())))
    return out


SHARED = ('flats', bays('P1:g'))
ROW = dict(rail='bars', rail_mat='M_Metal_Grey', step=0.2, slab=WHITE, out=0.9, deep=0.35, window=1.2, base=WHITE, roof=TILES, inset=6.3, rise=2.7, over=0.7,
           gables=(26, 206), end=GREY, eaves=WHITE)

# ---- no. 2, corner of corso Sebastopoli: white balconies, sand panels, a dark red top floor ----
TOP_2 = bays('W4.4:m W2.8:m W2.8:m W4.2:m W2.8:m W2.8:m W4.4:m')
AGNELLI_2 = dict(
    name='SM_Block_Agnelli_2', front=116, floors=7,
    outline=[(145.5, 339.5), (149.0, 332.4), (151.8, 333.8), (154.0, 329.3), (140.3, 322.5), (146.3, 310.6), (168.9, 321.9), (157.2, 345.3)],
    style=dict(ROW, wall=SAND, kept='Facade_Block_Grey', first=4.0, storey=3.2, rail_mat=PAINT, out=1.0, gables=((206, 13.1), (296, 13.3)), rise=2.5,
               roofline=[(145.5, 339.5), (151.2, 327.9), (140.3, 322.5), (146.3, 310.6), (168.9, 321.9), (157.2, 345.3)],
               rows={116: {5: TOP_2}, 26: {5: TOP_2}}),
    sides={(116, 26.2): ('', bays('B4.2:w P0.6:t WW5:p P0.5:t B4:w P0.5:t WW5:p P0.6:t G5:w')), (26, 25.3): ('', bays('G5:w P0.6:t WW5:p P0.5:t B4:w P0.5:t WW5:p P0.6:t B4.2:w')),
           (206, 13.1): ('', bays('P1:g')), (296, 13.3): ('', bays('P1:g')), (296, 7.9): ('', bays('N1.8 W2.8 B3.3')), (296, 5): ('', bays('W2.6 P2.4')),
           (26, 3.1): ('', bays('P1')), (206, 15.3): ('', bays('B4.4 W3.2 N1.8 B5.9'))})

# ---- no. 4: the lowest of the row ----
AGNELLI_4 = dict(
    name='SM_Block_Agnelli_4', front=116, floors=5, outline=[(138.8, 353.1), (145.5, 339.5), (157.2, 345.3), (150.5, 359.0)],
    style=dict(ROW, wall=WHITE, first=4.0, storey=3.1, shaft=CONCRETE, shaft_depth=0.9, doors={116: (0.5,)},
               rows={116: {k: bays('W3.5 W4.1:r W4.1:r W3.5') for k in (0, 1, 2)}}),
    sides={(116, 15.3): ('shops', bays('W3.5 B4.1 B4.1 W3.5')), (26, 13.1): SHARED, (206, 13.1): SHARED, (296, 15.2): ('flats', bays('BB7.2 CW2.3 BB5.7'))})

# ---- no. 6: white above, dark red brick between white balconies below; a white tower of the stairs behind ----
AGNELLI_6 = dict(
    name='SM_Block_Agnelli_6', front=116, floors=6, outline=[(129.5, 371.5), (138.8, 353.1), (150.5, 359.0), (141.2, 377.1)],
    style=dict(ROW, wall=WHITE, first=4.0, storey=3.2, shaft=WHITE, shaft_depth=1.2, doors={116: (0.5,)},
               rows={116: {k: bays('B3.9 W3.7:r B5.2:r W3.7:r B4.1') for k in (0, 1, 2)}}, boxes=[(296, 0.69, 3.4, 3.6, -1.2, 2.6, WHITE)]),
    sides={(116, 20.3): ('shops', bays('B3.9 W3.7 BB5.2 W3.7 B4.1')), (26, 13.1): SHARED, (206, 13): SHARED,
           (296, 20.6): ('flats', bays('BB6.3 BB6.2 CW3.3 BB4.8'))})

# ---- no. 8: the same red brick, one floor more; brick-coloured behind ----
AGNELLI_8 = dict(
    name='SM_Block_Agnelli_8', front=116, floors=7, outline=[(122.2, 386.1), (129.5, 371.5), (141.2, 377.1), (134.0, 391.9)],
    style=dict(ROW, wall=WHITE, first=4.0, storey=3.2, shaft=ROSE, shaft_depth=1.2, doors={116: (0.5,)},
               rows={116: {k: bays('B3.3:r W3.8:r W3.8:r B3.3:r') for k in (0, 1, 2)}}, boxes=[(296, 0.37, 2.4, 3.4, -1.2, 2.6, CONCRETE)]),
    sides={(116, 16.5): ('shops', bays('B3.2 BB7.6 B3.2')), (26, 13): SHARED, (206, 13.1): SHARED,
           (296, 16.3): ('flats', bays('B5:r C2.2 N1.8:r BB7.4:r'))})

# ---- no. 10: white bays with balconies on either side of a brick panel; loggias at the top ----
AGNELLI_10 = dict(
    name='SM_Block_Agnelli_10', front=116, floors=7, outline=[(115.0, 400.5), (122.2, 386.1), (134.0, 391.9), (126.9, 406.5)],
    style=dict(ROW, wall=SAND, first=4.0, storey=3.25, rail_mat=PAINT, doors={116: (0.5,)},
               rows={116: {5: bays('L4.1 P0.5 WW6.8 P0.5 L4.1'), 0: bays('B4.1:w P0.5:w WW6.8:w P0.5:w B4.1:w')}}),
    sides={(116, 16.2): ('shops', bays('B4.1:w P1.9 WW4:q P1.9 B4.1:w')), (26, 13.1): SHARED, (206, 13.3): SHARED,
           (296, 16.1): ('flats', bays('B3.8:s N2.6:s W2.9:s BB6.6:s'))})

# ---- no. 12-14: brown brick, two balconies in the middle, pale on top ----
AGNELLI_12 = dict(
    name='SM_Block_Agnelli_12', front=116, floors=7, outline=[(115.0, 400.5), (126.9, 406.5), (121.4, 418.3), (109.3, 412.3)],
    style=dict(ROW, wall=BROWN, first=4.0, storey=3.2, doors={116: (0.5,)},
               rows={116: {5: bays('WW6.5:c WW6.5:c'), 0: bays('W3:w B3.5:w B3.5:w W3:w')}}),
    sides={(114, 13): ('shops', bays('W3 B3.5 B3.5 W3')), (26, 13.3): SHARED, (206, 13.5): SHARED, (295, 13.1): ('flats', bays('B3.1:s W2.6:s B4.4:s W3:s'))})

# ---- no. 14-16, corner of via Baltimora: a pale grey panel between two columns of small balconies ----
AGNELLI_14 = dict(
    name='SM_Block_Agnelli_14', front=116, floors=8,
    outline=[(98.0, 427.9), (104.0, 415.7), (106.8, 417.1), (109.3, 412.3), (121.4, 418.3), (114.7, 431.7), (112.8, 435.4)],
    style=dict(ROW, wall=GREY, first=3.4, storey=2.95, rail_mat=PAINT, deep=0.7, out=0.6, gables=(26,), doors={116: (0.5,)}),
    sides={(116, 19.2): ('shops', bays('P1.9:f B3:f W3.1 W3.1 W3.1 B3:f P1:f')), (206, 16.6): ('flats', bays('B3:c W3.2:c N1.8:c W3.2:c P5.4:g')),
           (26, 13.5): SHARED, (296, 13.6): SHARED, (26, 3.1): ('flats', bays('P1:s')), (297, 5.4): ('flats', bays('B5.4:s'))})

# ---- no. 18, corner of via Baltimora: a grey panel with white loggias in a cream frame, a top floor behind a cornice ----
AGNELLI_18 = dict(
    name='SM_Block_Agnelli_18', front=116, floors=10, outline=[(87.6, 475.5), (102.8, 444.9), (90.4, 438.8), (75.2, 469.3)],
    style=dict(ROW, wall=CREAM, kept='Facade_Block_Grey', first=4.0, out=0.8, deep=0.6, window=1.5, gables=(206,), awning='M_Cloth_Beige', awnings=0.1,
               rows={116: {8: bays('B3.6 L7.6 L9.6 L7.6 B3.6')}, 26: {8: bays('L5.3 W3.2 N2.2 B2.8')}}),
    sides={(116, 34.2): ('', bays('B3.6 P0.5:g W3.6:g W3.6:g L4.4:v P0.3:g L4.3:v W3.6:g W3.6:g P0.9:g B3.6')), (26, 13.8): ('', bays('P5.3:g W3.2:g N2.2 B2.8')),
           (206, 13.9): ('', bays('P1:g')), (296, 34.1): ('', bays('P13.1:g B5.5 N2.4 W3 N2.4 W2.9 B4.5'))})

# ---- no. 20-26: a long front where pairs of windows and brown loggias alternate ----
LONG = 'B3.2:b WW6 BB6.3:b B3.3:b WW6 B3.5:b BB6.2:b WW5.7 BB6.2:b B3.5:b WW6 BB6.3:b B3.3:b WW6 B3.2:b'
AGNELLI_20 = dict(
    name='SM_Block_Agnelli_20', front=116, floors=10, budget=170000, outline=[(57.2, 536.6), (87.6, 475.5), (75.2, 469.3), (44.9, 530.5)],
    style=dict(ROW, wall=CREAM, kept='Facade_Block_Grey', first=4.0, rail_mat=PAINT, step=0.24, out=0.8, deep=0.9, window=1.3, awning='M_Cloth_Beige', awnings=0.12),
    sides={(116, 68.3): ('', bays(LONG)), (26, 13.9): ('', bays('P1:g')), (206, 13.7): ('', bays('P1:g')),
           (296, 68.3): ('', bays('W5.4:w B5.2:w D2:w B5.5:w N1.7:w W3.3:w W3.7:w B5.4:w D2:w B5.5:w N1.7:w W3.4:w W3.8:w B5:w D2:w B4.8:w W5:w'))})

# ---- no. 26-34, corner of via Filadelfia: ochre, white balconies that turn the corner ----
AGNELLI_32 = dict(
    name='SM_Block_Agnelli_32', front=116, floors=10, outline=[(57.2, 536.6), (38.7, 573.6), (37.0, 574.2), (25.6, 568.5), (44.9, 530.5)],
    style=dict(ROW, wall=OCHRE, first=4.0, rail_mat=PAINT, deep=0.5, out=1.0, window=1.3, gables=(26,), doors={116: (0.56,)}, shutter='M_Metal_DarkGreen',
               roofline=[(57.2, 536.6), (38.1, 574.8), (25.6, 568.5), (44.9, 530.5)],  # without the cut corner
               rows={k: {0: [(*b, WHITE) for b in bays(t)]} for k, t in
                     {116: 'G3.9 W3.3 W3.5 W3.5 B3.8 W3.8 B3.7 W3.7 W3.5 W3.4 B3.4', 206: 'B3 W1.9 W1.9 W1.9 W1.9 G2.6', 161: 'G1.8'}.items()}),
    sides={(116, 41.4): ('shops', bays('G3.9 W3.3 W3.5 W3.5 B3.8 W3.8 B3.7 W3.7 W3.5 W3.4 B3.4')), (160, 1.8): ('flats', bays('G1.8')),
           (206, 12.7): ('shops', bays('B3 W1.9 W1.9 W1.9 W1.9 G2.6')), (26, 13.7): SHARED,
           (296, 42.6): ('flats', bays('B4.6:s N2.6:s W3:s N2.6:s BB6:s BB6:s W4.7:s P13:o'))})
FILADELFIA_106 = dict(
    name='SM_Block_Filadelfia_106', front=206, floors=8, outline=[(6.2, 558.7), (25.6, 568.5), (31.5, 556.8), (12.1, 547.1)],
    style=dict(ROW, part=True, shutter='M_Metal_DarkGreen', wall=OCHRE, first=4.0, rail_mat=PAINT, deep=0.5, window=1.3, gables=(116, 296), end=OCHRE, inset=5.2, rise=2.4,
               attic=dict(inset=1.2, wall=OCHRE, outline=[(5.1, 558.1), (26.7, 569.1), (32.6, 557.4), (11.0, 546.5)])),
    sides={(206, 21.7): ('shops', bays('B4 W3.6 W3.6 B4.4 W3.7 P0.8')), (26, 21.7): ('flats', bays('W2.6:s N2:s W3:s N2:s B5:s N2:s W3:s N2:s')),
           (296, 13): ('flats', bays('P1')), (116, 13.1): SHARED})

BLOCKS = dict(Agnelli2=AGNELLI_2, Agnelli4=AGNELLI_4, Agnelli6=AGNELLI_6, Agnelli8=AGNELLI_8, Agnelli10=AGNELLI_10, Agnelli12=AGNELLI_12,
              Agnelli14=AGNELLI_14, Agnelli18=AGNELLI_18, Agnelli20=AGNELLI_20, Agnelli32=AGNELLI_32, Filadelfia106=FILADELFIA_106)
# name -> [(picture, bearing from the block to the camera, distance, height)]
VIEWS = dict(Agnelli2=[('Corner', 75, 68, 20), ('Court', 262, 62, 40)], Agnelli14=[('Corner', 145, 62, 20)], Agnelli18=[('Corner', 85, 85, 24)],
             Agnelli20=[('Corso', 130, 108, 24), ('Court', 282, 108, 34)], Agnelli32=[('Corner', 150, 90, 24), ('Court', 320, 92, 40)],
             Filadelfia106=[('Street', 222, 68, 22)])
VIEWS |= {n: [('Corso', 122, 55, 18), ('Court', 290, 55, 30)] for n in ('Agnelli4', 'Agnelli6', 'Agnelli8', 'Agnelli10', 'Agnelli12')}

if __name__ == '__main__':
    build_all(BLOCKS, VIEWS, 'Blocks_Stadio')
