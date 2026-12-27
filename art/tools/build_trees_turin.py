"""Street trees of Turin (A2): the species planted most in the city after the limes and planes already made, plus one more plane.

    blender --background --python art/tools/build_trees_turin.py            (`-- none`: only the files)

Which species: the 2013 census of the City of Turin (48,419 street trees, "Bilancio arboreo 2011-2016": plane 30.0%, lime 19.4%,
nettle tree 10.6%, maples 10.4%, horse chestnut 6.1%, plums and cherries 4.1%) and, for Santa Rita, the species street by street
of a Politecnico di Torino thesis (corso Cosenza: red Norway maples at the sides, upright oaks in the middle). Links in art/refs/README.md.

    SM_Tree_Celtis_A, _B   nettle tree: smooth grey trunk, wide round light crown
    SM_Tree_Acer_A         Norway maple: dense oval crown
    SM_Tree_Acer_B         the same, 'Crimson King', dark red leaves
    SM_Tree_Aesculus_A     horse chestnut: heavy dome, big leaves like a hand
    SM_Tree_Quercus_A      upright English oak ('Fastigiata'): a tall narrow column
    SM_Tree_Prunus_A       cherry plum: small, round, dark red
    SM_Tree_Platanus_B     a second, wider plane tree

Invented details: the single trees, grown by the seeded script of build_props.py with sizes usual for a mature street tree of
each species, chosen by eye; no tree of the city is copied. Oak, maples and horse chestnut borrow the lime's cracked brown bark.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes mathutils importable)

import nt_art as nt  # noqa: E402
from build_props import tree  # noqa: E402

BROWN = 'M_Bark_Tilia'


def trees():
    return [  # name, seed, height, trunk, radius, crown radii, crown centre, bark, leaves, cards, card size, openness
        tree('SM_Tree_Celtis_A', 31, 12.0, 3.0, 0.24, (4.1, 4.0, 4.0), 7.6, 'M_Bark_Celtis', 'M_Leaves_Celtis', 2100, 1.05, 0.30),
        tree('SM_Tree_Celtis_B', 37, 10.0, 2.8, 0.19, (3.2, 3.4, 3.3), 6.4, 'M_Bark_Celtis', 'M_Leaves_Celtis', 1500, 1.0, 0.30),
        tree('SM_Tree_Acer_A', 41, 10.5, 2.5, 0.20, (3.3, 3.2, 3.9), 6.4, BROWN, 'M_Leaves_Acer', 1700, 1.05, 0.40),
        tree('SM_Tree_Acer_B', 43, 9.5, 2.4, 0.18, (2.9, 3.0, 3.5), 5.8, BROWN, 'M_Leaves_Acer_Red', 1500, 1.0, 0.40),
        tree('SM_Tree_Aesculus_A', 47, 13.0, 2.7, 0.30, (4.2, 4.3, 5.0), 7.8, BROWN, 'M_Leaves_Aesculus', 2300, 1.30, 0.45),
        tree('SM_Tree_Quercus_A', 53, 14.0, 1.9, 0.20, (1.5, 1.5, 6.7), 7.3, BROWN, 'M_Leaves_Quercus', 1700, 0.85, 0.35),
        tree('SM_Tree_Prunus_A', 59, 5.6, 1.8, 0.11, (1.95, 1.9, 1.85), 3.7, 'M_Bark_Prunus', 'M_Leaves_Prunus', 850, 0.75, 0.35),
        tree('SM_Tree_Platanus_B', 61, 15.0, 4.2, 0.36, (5.3, 5.0, 5.2), 9.8, 'M_Bark_Platanus', 'M_Leaves_Platanus', 2600, 1.30, 0.25),
    ]


def main():
    nt.reset()
    grown = [t.export() for t in trees()]
    for t, x in zip(grown, (-28.5, -19.5, -12.0, -5.0, 3.5, 10.5, 15.5, 24.5)):
        t.place((x, 0, 0))
    nt.save('Trees_Turin')
    nt.write_qa('A2_Trees_Turin', grown)
    if 'none' in sys.argv:
        return
    nt.studio((-2, 0, 6.2), (-4, -44, 3.0), 24)
    nt.render(nt.ART / 'renders' / 'A2_Trees_Turin.jpg', (1900, 700), 20)
    for name, x, wide in (('Celtis', -24, 21), ('Acer', -8.5, 17), ('Aesculus_Quercus', 6.5, 21), ('Prunus_Platanus', 21, 24)):
        nt.camera((x, 0, 6.0), (x - 3, -wide, 2.0), 35)
        nt.render(nt.ART / 'renders' / 'A2_Trees_{}.jpg'.format(name), (1000, 800), 20)


if __name__ == '__main__':
    main()
