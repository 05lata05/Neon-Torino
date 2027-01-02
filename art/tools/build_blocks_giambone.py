"""The six twin towers of corso Giambone 46 int. 13-18: one model (made with block_kit.py), placed six times.

    blender --background --python art/tools/build_blocks_giambone.py                      (files and renders)
    ... -- Giambone46 draft C:/some/folder                                                (small render only)

Real data, OpenStreetMap: the outlines (metres [east, south] from the city's origin) and the ten floors; twins.py finds the six equal
(they differ by less than 30 cm). Arpa Piemonte, Edifici 3D 2017: 35 m to the roof (36 m for one of the six).
From Google Earth, looked at only (allowed by the project owner; nothing copied or traced), from close by and on all sides: six windows
on each long side, 3.5 m apart, in panels of pale brick framed by red strips; storeys of 3.3 m over a base with cellar slits; balconies
on the cut corners; blank walls; slits in the notches of the stairs, entrances at their foot; the brick box of the lifts.
Invented details (no source shows them well): what stands on the balconies and behind the windows, which shutters are down, the doors.
Simplified: the balconies some owners closed with glass are open; the six towers are equal down to their shutters; the roofs, in truth
of sheets of different greys, are one flat grey.

Prints the row for art/placements.json and does not write it.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402, F401 (first: it makes bmesh importable)

from build_blocks_piazza_santa_rita import build_all  # noqa: E402
from facade_parts import FINISHES, bays  # noqa: E402

TOWERS = [  # int. 16, 13, 18, 15, 14, 17
    [(443.9, 1824.8), (442.7, 1845.9), (446.7, 1847.7), (452.2, 1847.0), (453.8, 1839.6), (456.6, 1839.7), (457.3, 1847.3), (462.5, 1848.6), (466.7, 1847.4),
     (468.0, 1826.3), (464.2, 1824.5), (458.7, 1825.5), (457.1, 1832.4), (454.5, 1832.3), (453.5, 1825.4), (448.2, 1823.5)],
    [(399.2, 1765.3), (398.0, 1786.4), (402.0, 1788.2), (407.5, 1787.5), (409.1, 1780.1), (411.9, 1780.2), (412.6, 1787.8), (417.8, 1789.2), (422.0, 1787.9),
     (423.3, 1766.8), (419.5, 1765.1), (414.0, 1766.0), (412.4, 1773.0), (409.8, 1772.9), (408.7, 1765.9), (403.4, 1764.0)],
    [(429.6, 1858.3), (428.4, 1879.4), (432.4, 1881.2), (437.9, 1880.5), (439.5, 1873.1), (442.3, 1873.2), (443.0, 1880.8), (448.2, 1882.2), (452.5, 1880.9),
     (453.7, 1859.8), (449.9, 1858.0), (444.4, 1859.0), (442.8, 1865.9), (440.3, 1865.8), (439.2, 1858.9), (433.9, 1857.0)],
    [(384.0, 1798.3), (382.9, 1819.4), (386.9, 1821.2), (392.4, 1820.5), (394.0, 1813.1), (396.8, 1813.2), (397.5, 1820.8), (402.6, 1822.2), (406.9, 1820.9),
     (408.2, 1799.8), (404.4, 1798.1), (398.9, 1799.0), (397.3, 1805.9), (394.7, 1805.9), (393.6, 1798.9), (388.3, 1797.0)],
    [(460.2, 1790.5), (459.3, 1811.8), (463.0, 1813.4), (468.5, 1812.7), (470.1, 1805.2), (472.9, 1805.4), (473.6, 1813.0), (478.8, 1814.3), (483.0, 1813.1),
     (484.3, 1792.0), (480.5, 1790.2), (475.0, 1791.2), (473.4, 1798.1), (470.8, 1798.0), (469.8, 1791.0), (464.5, 1789.2)],
    [(369.4, 1831.2), (368.3, 1852.3), (372.3, 1854.1), (377.8, 1853.4), (379.4, 1846.0), (382.2, 1846.1), (382.9, 1853.7), (388.0, 1855.1), (392.3, 1853.8),
     (393.6, 1832.7), (389.8, 1830.9), (384.3, 1831.9), (382.7, 1838.8), (380.1, 1838.7), (379.0, 1831.8), (373.7, 1829.9)]]

FLANK = 'wall/0.6 window_slit*3 wall/1.6'
SIDES = {(273, 21.1): 'window_framed*6', (94, 21.1): 'window_framed*6', **{k: 'balcony_solid_brick' for k in ((204, 4.4), (164, 4.4), (25, 4.2), (343, 4.5))},
         **{k: 'wall' for k in ((173, 5.5), (194, 5.4), (350, 5.6), (20, 5.6))},
         (102, 7.6): FLANK, (283, 7.1): FLANK, (265, 7.6): 'wall/1.6 window_slit*3 wall/0.6', (82, 7.0): 'wall/1.6 window_slit*3 wall/0.6'}

GIAMBONE_46 = dict(
    name='SM_Block_Giambone_46', front=273, floors=10, outline=TOWERS[0], twins=TOWERS[1:],
    style=dict(FINISHES['sand_framed'], first=4.9, storey=3.3, shutter=('M_Metal_DarkGreen', 'M_Metal_DarkGreen', 'M_Cloth_Green', 'M_Metal_Grey', 'M_Paint_White'),
               awning='M_Cloth_Green', awnings=0.3, doors={182: (0.5,), 2: (0.5,)}, boxes=[(273, 0.5, 3.2, 6.5, 8.8, 3.2, 'M_Brick_Rose')]),
    sides={**{k: ('raised', bays(t)) for k, t in SIDES.items()}, **{k: ('flats', bays('window_slit/2.8', window=2.0)) for k in ((182, 2.8), (2, 2.6))}})

BLOCKS = dict(Giambone46=GIAMBONE_46)
# name -> [(picture, bearing from the block to the camera, distance, height)]
VIEWS = dict(Giambone46=[('Corso', 300, 75, 44), ('Entrance', 185, 62, 20)])

if __name__ == '__main__':
    build_all(BLOCKS, VIEWS, 'Blocks_Giambone')
