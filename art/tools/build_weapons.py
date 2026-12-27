"""What the player holds in the hand (A6): a wooden bat, a pistol, a pump shotgun, and the armoured vest.

    blender --background --python art/tools/build_weapons.py      (or plain Python with bpy)

Pivot in the hand that holds it; the barrel (or the bat) points forward, -Y in Blender. The vest is worn by the trunk of
SM_Person_C, so its pivot is that of the trunk: on the ground between the feet.
Invented: everything. No real make or model is portrayed, there are no marks or names on them.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from build_people import Body  # noqa: E402
from nt_art import Asset  # noqa: E402

BLACK, GREY, WOOD = 'M_Metal_Black', 'M_Metal_Grey', 'M_Wood_Bench'


def turned(a, profile, mat, seg=16):
    """A round solid along the Y axis: (y, radius) from the back to the front."""
    a.grid([[(r * math.cos(2 * math.pi * i / seg), y, r * math.sin(2 * math.pi * i / seg)) for i in range(seg + 1)] for y, r in profile], mat, flip=True)


def bat():
    a = Asset('SM_Weapon_Bat', 'Weapons', 1500, collision=False)
    turned(a, [(0.078, 0.0), (0.077, 0.018), (0.068, 0.024), (0.058, 0.019), (0.050, 0.0155)], WOOD)
    turned(a, [(0.050, 0.0162), (-0.170, 0.0162)], 'M_Rubber_Black')
    turned(a, [(-0.170, 0.0155), (-0.26, 0.0175), (-0.36, 0.0235), (-0.46, 0.029), (-0.56, 0.0315), (-0.68, 0.0320), (-0.705, 0.029),
               (-0.718, 0.020), (-0.722, 0.0)], WOOD)
    return a


def pistol():
    a = Asset('SM_Weapon_Pistol', 'Weapons', 1500, collision=False)
    a.box((0.026, 0.185, 0.030), (0, -0.075, 0.062), BLACK, bevel=0.004, seg=2)  # slide
    a.box((0.024, 0.150, 0.018), (0, -0.065, 0.038), GREY, bevel=0.003)  # frame
    a.prism([(-0.024, 0.032), (0.018, 0.032), (0.040, -0.062), (0.036, -0.072), (-0.006, -0.072)], 0.027, 'M_Rubber_Black', axis='x', bevel=0.005, seg=2)
    a.tube([(0, -0.030, 0.030), (0, -0.034, 0.004), (0, -0.062, 0.002), (0, -0.072, 0.030)], 0.0035, BLACK, seg=6)
    a.box((0.006, 0.006, 0.020), (0, -0.044, 0.018), GREY, bevel=0.002)  # trigger
    a.tube([(0, -0.166, 0.062), (0, -0.172, 0.062)], 0.008, GREY, seg=10)
    a.box((0.004, 0.008, 0.007), (0, -0.160, 0.080), BLACK)
    a.box((0.016, 0.008, 0.007), (0, 0.010, 0.080), BLACK)
    for i in range(5):
        a.box((0.0275, 0.003, 0.022), (0, -0.002 + i * 0.006, 0.062), GREY)
    return a


def shotgun():
    a = Asset('SM_Weapon_Shotgun', 'Weapons', 2000, collision=False)
    a.box((0.036, 0.210, 0.058), (0, -0.115, 0.050), BLACK, bevel=0.007, seg=2)  # receiver
    a.tube([(0, -0.21, 0.064), (0, -0.70, 0.064)], 0.0115, BLACK, seg=12)  # barrel
    a.tube([(0, -0.21, 0.036), (0, -0.60, 0.036)], 0.0125, GREY, seg=12)  # magazine
    a.tube([(0, -0.34, 0.036), (0, -0.50, 0.036)], 0.0215, WOOD, seg=14)  # pump
    for i in range(6):
        a.tube([(0, -0.355 - i * 0.026, 0.036), (0, -0.360 - i * 0.026, 0.036)], 0.0232, WOOD, seg=14)
    a.box((0.030, 0.012, 0.045), (0, -0.605, 0.050), BLACK, bevel=0.003)
    # the stock, from the receiver down to the shoulder
    a.prism([(-0.020, 0.072), (-0.020, 0.024), (0.030, 0.004), (0.090, -0.012), (0.295, -0.078), (0.295, 0.046), (0.090, 0.044), (0.040, 0.050)],
            0.034, WOOD, axis='x', bevel=0.010, seg=2)
    a.prism([(0.293, 0.047), (0.293, -0.079), (0.309, -0.081), (0.309, 0.047)], 0.036, 'M_Rubber_Black', axis='x', bevel=0.003)
    a.tube([(0, -0.045, 0.020), (0, -0.055, -0.006), (0, -0.095, -0.006), (0, -0.105, 0.020)], 0.0035, BLACK, seg=6)
    a.box((0.005, 0.005, 0.006), (0, -0.695, 0.078), GREY)
    return a


def vest():
    a = Body('SM_Weapon_Vest', 1.75)
    a.category = 'Weapons'
    a.budget = 2000
    a.loft([(0, 0.004, 0.190, 0.146, 0.98), (0, 0.002, 0.186, 0.150, 1.10), (0, 0.000, 0.184, 0.158, 1.26), (0, 0.004, 0.162, 0.146, 1.36)],
           BLACK, seg=24, power=2.6)
    for s in (-1, 1):
        a.box((0.055, 0.29, 0.018), (s * 0.105, 0.0, 1.425), BLACK, bevel=0.006, rot=(0, s * 12, 0))
        a.box((0.055, 0.020, 0.09), (s * 0.105, -0.131, 1.385), BLACK, bevel=0.006)
        a.box((0.085, 0.030, 0.10), (s * 0.075, -0.163, 1.08), 'M_Cloth_Grey', bevel=0.008, seg=2)
    a.box((0.20, 0.018, 0.045), (0, -0.161, 1.27), 'M_Cloth_Grey', bevel=0.005)
    return a


def main():
    nt.reset()
    made = [bat(), pistol(), shotgun(), vest()]
    for a in made:
        a.export()
    made[0].place((-0.35, 0.35, 0.95))
    made[1].place((-0.35, 0.05, 1.15))
    made[2].place((-0.35, 0.15, 1.32))
    made[3].place((0.25, 0.1, 0))
    nt.studio((-0.08, 0, 1.12), (-2.4, -0.9, 1.45), 60)
    nt.render(nt.ART / 'renders' / 'A6_Weapons.jpg', (1200, 850), 24)
    nt.save('Weapons')
    nt.write_qa('A6_Weapons', made)


if __name__ == '__main__':
    main()
