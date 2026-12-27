"""Plants of Piazza d'Armi that the other scripts do not grow (A2/A7).

    blender --background --python art/tools/build_trees_armi.py            (`-- none`: only the files)

    SM_Tree_Salix_A          rosemary willow (Salix eleagnos): a low wide shrub-tree with narrow grey-green leaves, round the pond
    SM_Tree_Acer_Japan_A     Japanese maple: small, flat red crown, for the maples given to the city in 2021
    SM_Reeds                 a clump of the pond's edge: bulrush with its brown heads, sedge, yellow flag iris in flower

Which species: city council paper 2017 01591 (willows, Typha latifolia, Carex, Juncus, Iris pseudacorus) and the plaque of the
maples; links in art/refs/README.md. Invented: the single plants, grown by the seeded script of build_props.py with the size usual
for the species. The willow borrows the lime's bark, the maple the smooth one of the cherry plum.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes mathutils importable)

import nt_art as nt  # noqa: E402
from build_props import tree  # noqa: E402


def reeds():
    rnd = random.Random(71)
    a = nt.Asset('SM_Reeds', 'Trees', 4000, collision=False)

    def blade(x, y, h, w, lean, ang, mat):
        d = (math.cos(ang), math.sin(ang))
        n = (-d[1] * w / 2, d[0] * w / 2)
        pts = [(x + d[0] * lean * t * t, y + d[1] * lean * t * t, h * (t - 0.25 * lean * t * t)) for t in (0, 0.4, 0.75, 1)]
        for k, (p, q) in enumerate(zip(pts, pts[1:])):
            u, v = 1 - 0.28 * k, 1 - 0.28 * (k + 1) if k < 2 else 0.05
            a.quad([(p[0] - n[0] * u, p[1] - n[1] * u, p[2]), (p[0] + n[0] * u, p[1] + n[1] * u, p[2]),
                    (q[0] + n[0] * v, q[1] + n[1] * v, q[2]), (q[0] - n[0] * v, q[1] - n[1] * v, q[2])], mat, both=True)
    for k in range(120):
        r, t = 0.75 * math.sqrt(rnd.random()), rnd.uniform(0, 6.283)
        blade(r * math.cos(t), r * math.sin(t), rnd.uniform(1.1, 1.9), 0.022, rnd.uniform(0.1, 0.5), rnd.uniform(0, 6.283), 'M_Grass_Park')
    for k in range(90):  # sedge at the edge
        t = rnd.uniform(0, 6.283)
        blade(0.85 * math.cos(t), 0.85 * math.sin(t), rnd.uniform(0.4, 0.8), 0.012, rnd.uniform(0.3, 0.7), t + rnd.gauss(0, 0.6), 'M_Grass_Park')
    for k in range(9):  # bulrush heads
        r, t, h = 0.6 * math.sqrt(rnd.random()), rnd.uniform(0, 6.283), rnd.uniform(1.6, 2.1)
        x, y = r * math.cos(t), r * math.sin(t)
        a.cyl(0.005, h, (x, y, h / 2), 'M_Grass_Park', seg=4, cap=False)
        a.cyl(0.014, 0.17, (x, y, h - 0.14), 'M_Bark_Prunus', seg=7)
    for k in range(7):  # iris flowers
        r, t, h = 0.8, rnd.uniform(0, 6.283), rnd.uniform(0.8, 1.05)
        x, y = r * math.cos(t), r * math.sin(t)
        a.cyl(0.005, h, (x, y, h / 2), 'M_Grass_Park', seg=4, cap=False)
        for j in range(3):
            u = j * 2.094 + t
            d, n = (math.cos(u) * 0.055, math.sin(u) * 0.055), (-math.sin(u) * 0.022, math.cos(u) * 0.022)
            a.quad([(x, y, h), (x + d[0] * .6 - n[0], y + d[1] * .6 - n[1], h + 0.02), (x + d[0], y + d[1], h - 0.03),
                    (x + d[0] * .6 + n[0], y + d[1] * .6 + n[1], h + 0.02)], 'M_GTT_Yellow', both=True)
    return a


def plants():
    return [
        tree('SM_Tree_Salix_A', 83, 5.6, 0.7, 0.13, (2.9, 2.8, 2.5), 3.1, 'M_Bark_Tilia', 'M_Leaves_Salix', 1500, 0.95, 0.35),
        tree('SM_Tree_Acer_Japan_A', 89, 3.4, 0.9, 0.07, (1.7, 1.6, 1.1), 2.2, 'M_Bark_Prunus', 'M_Leaves_Acer_Red', 800, 0.6, 0.35),
        reeds(),
    ]


def main():
    nt.reset()
    grown = [p.export() for p in plants()]
    for p, x in zip(grown, (-4.5, 1.0, 4.5)):
        p.place((x, 0, 0))
    nt.save('Trees_Armi')
    nt.write_qa('A7_Trees_Armi', grown)
    if 'none' in sys.argv:
        return
    nt.studio((-0.6, 0, 2.4), (-1.5, -17, 1.8), 34)
    nt.render(nt.ART / 'renders' / 'A7_Trees_Armi.jpg', (1300, 700), 20)


if __name__ == '__main__':
    main()
