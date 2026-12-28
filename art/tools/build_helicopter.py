"""Police helicopter (A6): the body with its skids, the main rotor and the tail rotor, each turning about its own pivot.

    blender --background --python art/tools/build_helicopter.py            (`-- none`: only the files)

Contract: SM_Police_Helicopter has its pivot on the ground under the main mast, front = Blender's -Y (Unreal's +X);
SM_Police_Helicopter_Rotor has it on the mast, SM_Police_Helicopter_Tail on the hub (it turns about the side-to-side axis).
Mast: 3.05 m up; tail hub: 6.65 m behind, 2.25 m up, 0.24 m to the left of who flies.

Invented details: everything. A light helicopter of no particular make, in the light blue and white of the game's police cars, without
emblems or lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

PAINT, WHITE, GLASS, BLACK, STEEL = 'M_Paint_Police', 'M_Paint_White', 'M_Glass_Dark', 'M_Metal_Black', 'M_Metal_Grey'


def ring(y, rx, up, down, z, n=20):
    return [(rx * math.copysign(abs(math.cos(t)) ** 0.8, math.cos(t)), y, z + (up if math.sin(t) > 0 else down) * math.copysign(abs(math.sin(t)) ** 0.8, math.sin(t)))
            for t in (2 * math.pi * k / n for k in range(n))]


def body():
    a = Asset('SM_Police_Helicopter', 'Vehicles', 14000, collision=False)
    # y (front negative), half width, above, below, height of the middle
    nose = [(-2.72, 0.04, 0.04, 0.04, 1.05), (-2.62, 0.30, 0.22, 0.20, 1.07), (-2.30, 0.56, 0.52, 0.42, 1.12), (-1.80, 0.72, 0.86, 0.58, 1.20), (-1.20, 0.79, 1.06, 0.66, 1.26)]
    cabin = [(-1.20, 0.79, 1.06, 0.66, 1.26), (-0.30, 0.82, 1.14, 0.70, 1.30), (0.60, 0.80, 1.12, 0.68, 1.32), (1.30, 0.62, 0.92, 0.46, 1.44), (1.95, 0.34, 0.48, 0.22, 1.72), (2.40, 0.20, 0.24, 0.17, 1.86)]
    boom = [(2.40, 0.20, 0.24, 0.17, 1.86), (4.40, 0.14, 0.15, 0.13, 1.98), (6.55, 0.09, 0.10, 0.09, 2.10), (6.85, 0.02, 0.03, 0.03, 2.12)]
    a.grid([ring(*s) for s in nose], GLASS, close_u=True, flip=True)
    a.grid([ring(*s) for s in cabin], PAINT, close_u=True, flip=True)
    a.grid([ring(*s) for s in boom], WHITE, close_u=True, flip=True)
    # the floor of the nose, the white band, doors with their panes
    a.grid([ring(y, rx * 1.012, 0.0, dn * 1.02, z) for y, rx, up, dn, z in nose[1:] + cabin[1:4]], PAINT, close_u=True, flip=True)
    a.grid([ring(y, rx * 1.012, 0.10, 0.10, z - 0.22) for y, rx, up, dn, z in cabin[:4]], WHITE, close_u=True, flip=True)
    for s in (-1, 1):
        a.box((0.03, 0.72, 0.56), (s * 0.775, -0.62, 1.86), GLASS, bevel=0.06, rot=(0, s * -14, 0))
        a.box((0.03, 0.78, 0.50), (s * 0.765, 0.30, 1.88), GLASS, bevel=0.06, rot=(0, s * -14, 0))
        a.box((0.03, 0.12, 0.03), (s * 0.835, -0.30, 1.36), BLACK)
    # engine cowling, mast, exhaust
    a.box((0.72, 1.75, 0.42), (0, 0.45, 2.46), PAINT, bevel=0.14, seg=3)
    a.box((0.50, 0.06, 0.20), (0, -0.43, 2.48), BLACK, bevel=0.02)
    a.tube([(0, 0, 2.6), (0, 0, 3.02)], [0.12, 0.07], STEEL, seg=12)
    for s in (-1, 1):
        a.tube([(s * 0.22, 1.20, 2.50), (s * 0.24, 1.62, 2.54)], 0.09, BLACK, seg=12)
    # fins
    a.prism([(6.15, 2.06), (6.75, 2.95), (7.05, 2.95), (6.85, 2.05), (6.95, 1.45), (6.72, 1.45)], 0.06, PAINT, axis='x', bevel=0.01)
    a.box((1.55, 0.34, 0.045), (0, 5.55, 2.05), WHITE, bevel=0.015)
    for s in (-1, 1):
        a.box((0.04, 0.46, 0.36), (s * 0.78, 5.58, 2.05), PAINT, bevel=0.015)
    a.tube([(0.02, 6.65, 2.25), (0.22, 6.65, 2.25)], 0.05, STEEL, seg=10)
    # skids
    for s in (-1, 1):
        a.tube([(s * 1.05, -1.95, 0.24), (s * 1.05, -1.70, 0.05), (s * 1.05, 1.35, 0.05)], 0.045, BLACK, seg=8)
        for y in (-0.95, 0.75):
            a.tube([(s * 0.45, y, 0.72), (s * 0.85, y, 0.50), (s * 1.05, y, 0.05)], 0.035, BLACK, seg=8)
    # searchlight under the nose, beacon
    a.cyl(0.17, 0.26, (0, -1.75, 0.50), BLACK, axis='y', seg=16)
    a.cyl(0.15, 0.02, (0, -1.89, 0.50), 'M_Light_White', axis='y', seg=16)
    a.cyl(0.07, 0.10, (0, 2.2, 2.16), 'M_Light_Blue', seg=10)
    return a


def rotor():
    a = Asset('SM_Police_Helicopter_Rotor', 'Vehicles', 1500, collision=False)
    a.cyl(0.13, 0.14, (0, 0, 0), STEEL, seg=12)
    for k in range(4):
        t = math.pi / 2 * k
        c, s = math.cos(t), math.sin(t)
        a.box((4.75, 0.23, 0.025), (2.55 * c, 2.55 * s, 0.02), BLACK, rot=(4, 0, math.degrees(t)))
        a.box((0.35, 0.235, 0.027), (4.72 * c, 4.72 * s, 0.02), WHITE, rot=(4, 0, math.degrees(t)))
    return a


def tail():
    a = Asset('SM_Police_Helicopter_Tail', 'Vehicles', 600, collision=False)
    a.cyl(0.06, 0.08, (0, 0, 0), STEEL, axis='x', seg=10)
    for k in range(2):
        a.box((0.02, 0.11, 1.55), (0.03, 0, 0), BLACK, rot=(90 * k, 0, 0))
    return a


def main():
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    kit = [body(), rotor(), tail()]
    for a in kit:
        a.export()
    for a, at in zip(kit, ((0, 0, 0), (0, 0, 3.05), (0.24, 6.65, 2.25))):
        a.place(at)
    nt.save('Police_Helicopter')
    nt.write_qa('A6_Police_Helicopter', kit)
    if 'none' in words:
        return
    nt.studio((0, 1, 1.5), (0, -10, 2), 60)
    nt.camera((0, 1.6, 1.5), (9.5, -9.5, 4.2), 35)
    nt.render(nt.ART / 'renders' / 'A6_Police_Helicopter.jpg', (1200, 675), 24)


if __name__ == '__main__':
    main()
