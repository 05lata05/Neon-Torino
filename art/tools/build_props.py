"""Street furniture and trees of art/ASSETS.md (A2), and the A0 calibration arrow.

    blender --background --python art/tools/build_props.py      (or: python art/tools/build_props.py, with bpy)

Real data: the sizes in the contract (art/ASSETS.md). Invented details: the shapes, drawn from memory of what stands
on Turin's streets (green cast-iron-like benches with wooden slats, green round bins, dark green poles with an LED head,
glass shelters, yellow and blue stop signs with generic lettering, no logos); the trees are grown by a seeded script
with the proportions of a street lime (dense egg-shaped crown) and of a plane tree (tall trunk, wide open crown).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

PROPS, TREES = 'Props', 'Trees'


def arrow():
    """1 x 1 x 2 m block: arrow on top pointing to the front (-Y), F on the front, R on the object's own right."""
    a = Asset('SM_Calibration_Arrow', 'Test', 1000)
    a.box((1, 1, 2), (0, 0, 1), 'M_Calibration_Body', bevel=0.01)
    pts = [(-0.18, 0.4), (-0.18, -0.02), (-0.42, -0.02), (0, -0.44), (0.42, -0.02), (0.18, -0.02), (0.18, 0.4)]
    a.prism(pts, 0.002, 'M_Calibration_Arrow', axis='z', at=(0, 0, 2.0))
    w, h, t = 0.34, 0.5, 0.09  # strokes of the letters
    f = [((t, h), (-w / 2 + t / 2, 0)), ((w, t), (0, h / 2 - t / 2)), ((w * 0.75, t), (-w * 0.125, 0.02))]
    r = f[:2] + [((w, t), (0, 0.02)), ((t, h / 2), (w / 2 - t / 2, h / 4)), ((t, h * 0.56), (0.055, -h / 4 + 0.01))]
    for size, at in f:
        k = 0.001 * (size[0] < size[1])  # the crossing strokes are on two levels: no flicker where they overlap
        a.box((size[0], 0.004 + k, size[1]), (at[0], -0.5, 1.1 + at[1]), 'M_Calibration_Letter')
    for k, (size, at) in enumerate(r):
        # the object faces -Y, so its own right is -X; the letter is written for someone looking at that side
        a.box((0.004 + 0.001 * k, size[0], size[1]), (-0.5, -at[0], 1.1 + at[1]), 'M_Calibration_Letter',
              rot=(-32, 0, 0) if k == 4 else None)
    return a.collide((1, 1, 2), (0, 0, 1))


def bin_street():
    """The dark green cylinder with a rounded hood seen on piazza Santa Rita."""
    a = Asset('SM_Bin_Street', PROPS, 1000)
    g = 'M_Metal_DarkGreen'
    a.lathe([(0.20, 0.0), (0.215, 0.02), (0.215, 0.06), (0.235, 0.08), (0.24, 0.56), (0.25, 0.58), (0.25, 0.60)], (0, 0, 0), g, seg=24)
    # hood: closed at the back and on the sides, open at the front between 0.62 and 0.76 m
    seg, half_open = 24, math.radians(52)
    ring = [half_open + (2 * math.pi - 2 * half_open) * k / seg for k in range(seg + 1)]
    rows = [[(0.235 * math.sin(t), -0.235 * math.cos(t), z) for t in ring] for z in (0.60, 0.77)]
    a.grid(rows, g)
    a.grid([[(x * 0.97, y * 0.97, z) for x, y, z in r] for r in rows], 'M_Metal_Black', flip=True)
    a.lathe([(0.24, 0.765), (0.235, 0.81), (0.19, 0.865), (0.10, 0.895), (0.0, 0.9)], (0, 0, 0), g, seg=24)
    a.lathe([(0.0, 0.60), (0.235, 0.60)], (0, 0, 0), 'M_Metal_Black', seg=24)
    a.lathe([(0.243, 0.40), (0.246, 0.41), (0.246, 0.44), (0.243, 0.45)], (0, 0, 0), 'M_Metal_Grey', seg=24)
    return a.collide((0.46, 0.46, 0.9), (0, 0, 0.45))


def toret():
    """Turin's green cast-iron drinking fountain with the bull's head ("toret")."""
    a = Asset('SM_Toret', PROPS, 6000)
    g = 'M_Metal_DarkGreen'
    a.box((0.52, 0.80, 0.05), (0, -0.12, 0.025), 'M_Luserna_Stone', bevel=0.008)
    a.box((0.40, 0.36, 0.12), (0, 0.06, 0.11), g, bevel=0.02, seg=2)
    a.box((0.33, 0.30, 0.62), (0, 0.06, 0.46), g, bevel=0.025, seg=2)
    for s in (-1, 1):  # recessed-looking panels
        a.box((0.02, 0.20, 0.44), (s * 0.17, 0.06, 0.47), g, bevel=0.008)
    a.box((0.24, 0.02, 0.36), (0, -0.095, 0.40), g, bevel=0.008)
    a.box((0.40, 0.37, 0.06), (0, 0.06, 0.79), g, bevel=0.015, seg=2)
    a.box((0.35, 0.32, 0.05), (0, 0.06, 0.84), g, bevel=0.015, seg=2)
    a.lathe([(0.175, 0.86), (0.17, 0.92), (0.13, 0.99), (0.07, 1.035), (0.045, 1.05), (0.05, 1.075), (0.035, 1.10), (0.0, 1.11)],
            (0, 0.06, 0), g, seg=20)
    # bull's head: skull, muzzle, ears, horns, spout
    a.lathe([(0.0, -0.10), (0.075, -0.08), (0.095, -0.01), (0.09, 0.05), (0.06, 0.09), (0.0, 0.10)], (0, -0.13, 0.67), g, seg=16)
    a.cyl(0.075, 0.14, (0, -0.20, 0.625), g, axis='y', seg=14, r2=0.09, rot=(18, 0, 0))
    a.box((0.12, 0.05, 0.07), (0, -0.275, 0.60), g, bevel=0.02, seg=2)
    for s in (-1, 1):
        a.tube([(s * 0.05, -0.14, 0.74), (s * 0.11, -0.16, 0.765), (s * 0.145, -0.17, 0.81), (s * 0.13, -0.18, 0.85)],
               [0.02, 0.018, 0.013, 0.004], g, seg=8)
        a.box((0.09, 0.02, 0.04), (s * 0.13, -0.13, 0.70), g, bevel=0.008, rot=(0, s * -20, 0))
        a.box((0.018, 0.012, 0.018), (s * 0.045, -0.225, 0.69), 'M_Metal_Black', bevel=0.004)
        a.box((0.014, 0.01, 0.014), (s * 0.025, -0.302, 0.61), 'M_Metal_Black')
    a.cyl(0.014, 0.05, (0, -0.315, 0.575), 'M_Metal_Grey', axis='y', seg=8)
    a.cyl(0.005, 0.46, (0, -0.335, 0.34), 'M_Glass_Dark', seg=6)  # the water, always running
    # basin with its grate
    a.lathe([(0.15, 0.05), (0.19, 0.09), (0.20, 0.13), (0.18, 0.13), (0.14, 0.08), (0.0, 0.07)], (0, -0.33, 0), g, seg=20)
    for k in range(-2, 3):
        a.box((0.012, 2 * math.sqrt(0.0324 - (0.06 * k) ** 2), 0.012), (0.06 * k, -0.33, 0.12), 'M_Metal_Black')
    return a.collide((0.45, 0.75, 1.1), (0, -0.1, 0.55))


def barrier():
    """Green pedestrian railing with St Andrew's crosses, 2 m: along kerbs and islands of the squares."""
    a = Asset('SM_Barrier_Turin', PROPS, 1500)
    g = 'M_Metal_DarkGreen'
    for x in (-0.98, 0.98):
        a.box((0.06, 0.06, 1.02), (x, 0, 0.51), g, bevel=0.008)
        a.box((0.075, 0.075, 0.03), (x, 0, 1.035), g, bevel=0.012)
        a.box((0.14, 0.14, 0.012), (x, 0, 0.006), g)
    for z, t in ((0.94, 0.045), (0.22, 0.035), (0.80, 0.025)):
        a.box((1.92, t, t), (0, 0, z), g, bevel=0.006)
    a.box((0.035, 0.035, 0.60), (0, 0, 0.51), g)
    for c in (-0.48, 0.48):
        ang = math.degrees(math.atan2(0.57, 0.92))
        for s in (-1, 1):
            a.box((1.08, 0.022, 0.028), (c, 0.012 * s, 0.51), g, rot=(0, s * ang, 0))
        a.cyl(0.05, 0.05, (c, 0, 0.51), g, axis='y', seg=12)
    return a.collide((2.0, 0.1, 1.04), (0, 0, 0.52))


def bollard():
    """Stone bollard with a rounded head, as in front of the Santuario."""
    a = Asset('SM_Bollard_Stone', PROPS, 800)
    a.lathe([(0.17, 0), (0.17, 0.64), (0.155, 0.66), (0.155, 0.70), (0.175, 0.72), (0.175, 0.80), (0.14, 0.88), (0.07, 0.93), (0.0, 0.945)],
            (0, 0, 0), 'M_Stone_Light', seg=20)
    return a.collide((0.32, 0.32, 0.94), (0, 0, 0.47))


def dumpster():
    """Large waste container on wheels with a rounded lid (dark grey, green lid), generic: no operator's marks."""
    a = Asset('SM_Dumpster', PROPS, 2500)
    d, g = 'M_Metal_Black', 'M_Metal_DarkGreen'
    lo = [(-0.62, -0.38), (0.62, -0.38), (0.62, 0.38), (-0.62, 0.38)]
    hi = [(-0.68, -0.52), (0.68, -0.52), (0.68, 0.52), (-0.68, 0.52)]
    a.grid([[(x, y, 0.20) for x, y in lo + lo[:1]], [(x, y, 1.05) for x, y in hi + hi[:1]]], d, smooth=False)
    a.box((1.24, 0.76, 0.02), (0, 0, 0.21), d)
    a.box((1.44, 1.12, 0.06), (0, 0, 1.06), d, bevel=0.015)
    n = 10
    arc_ = [(-0.54 + 1.08 * k / n, 1.09 + 0.24 * math.sin(math.pi * k / n) ** 0.7) for k in range(n + 1)]
    a.prism(arc_ + [(0.54, 1.085), (-0.54, 1.085)], 1.38, g, axis='x', smooth=False)
    for x in (-0.45, 0, 0.45):
        a.box((0.05, 0.03, 0.75), (x, -0.475, 0.63), d, rot=(9.3, 0, 0), bevel=0.008)
    for s in (-1, 1):
        a.cyl(0.022, 0.18, (s * 0.76, 0, 0.98), 'M_Metal_Grey', axis='x', seg=8)
        for y in (-0.30, 0.30):
            a.cyl(0.095, 0.045, (s * 0.52, y, 0.095), 'M_Rubber_Black', axis='x', seg=14)
            a.box((0.06, 0.05, 0.12), (s * 0.52, y, 0.16), 'M_Metal_Grey')
    for s in (-1, 1):  # reflective strips
        for k in range(3):
            a.box((0.05, 0.006, 0.12), (s * (0.60 - 0.07 * k), -0.512, 0.92), 'M_Paint_Red' if k % 2 == 0 else 'M_Paint_White', rot=(9.3, 0, 0))
    return a.collide((1.4, 1.05, 1.3), (0, 0, 0.65))


def traffic_light():
    """Dark green pole with a three-light signal for cars (green on) and one for people on the side."""
    a = Asset('SM_TrafficLight_Turin', PROPS, 4000)
    g, b = 'M_Metal_DarkGreen', 'M_Metal_Black'
    a.lathe([(0.11, 0), (0.11, 0.04), (0.075, 0.08), (0.07, 0.9), (0.055, 0.95), (0.05, 3.35), (0.0, 3.4)], (0, 0, 0), g, seg=14)

    def signal(turn, z, lights, size):
        t = Matrix.Rotation(math.radians(turn), 4, 'Z')

        def at(x, y, zz):
            return tuple(t @ Vector((x, y, zz)))
        h = size * 1.32 * len(lights)
        a.box((size * 1.35, 0.17, h), at(0, -0.20, z + h / 2), g, bevel=0.03, seg=2, rot=(0, 0, turn))
        for zz in (z + 0.12, z + h - 0.12):
            a.box((0.05, 0.12, 0.04), at(0, -0.08, zz), g, rot=(0, 0, turn))
        for k, mat in enumerate(lights):
            zc = z + size * 1.32 * (k + 0.5)
            ring = [at(size * 0.5 * math.cos(q), -0.291, zc + size * 0.5 * math.sin(q)) for q in [2 * math.pi * i / 18 for i in range(18)]]
            a.quad(ring, mat)
            # visor: a half tube above the lamp
            arc_ = [math.pi * (i / 10) for i in range(11)]
            rows = [[at(size * 0.54 * math.cos(q), y, zc + size * 0.54 * math.sin(q)) for q in arc_] for y in (-0.285, -0.285 - size * 0.8)]
            a.grid(rows, b)
            a.grid([[p for p in r] for r in rows], b, flip=True)
    signal(0, 2.35, ['M_Light_Green', 'M_Light_Amber', 'M_Light_Off_Red'], 0.21)
    signal(90, 2.15, ['M_Light_Off_Red', 'M_Light_Red'], 0.20)
    a.box((0.10, 0.09, 0.16), (0, 0.09, 1.05), 'M_GTT_Yellow', bevel=0.015, seg=2)  # button box for people
    return a.collide((0.18, 0.18, 3.4), (0, 0, 1.7))


def stripe():
    """One stripe of a zebra crossing, 3 x 0.5 m along the road; it lies 1 cm above the ground."""
    a = Asset('SM_Road_Stripe', PROPS, 20, collision=False)
    a.quad([(-0.25, -1.5, 0.012), (0.25, -1.5, 0.012), (0.25, 1.5, 0.012), (-0.25, 1.5, 0.012)], 'M_Road_Paint_White')
    return a


def dash():
    """Dash of the line between two lanes, 3 x 0.12 m along the road."""
    a = Asset('SM_Road_Dash', PROPS, 20, collision=False)
    a.quad([(-0.06, -1.5, 0.012), (0.06, -1.5, 0.012), (0.06, 1.5, 0.012), (-0.06, 1.5, 0.012)], 'M_Road_Paint_White')
    return a


def blue_line():
    """Line of a paid parking place, 5.3 x 0.12 m along the road, with the mark at its end."""
    a = Asset('SM_Road_Line_Blue', PROPS, 20, collision=False)
    a.quad([(-0.06, -2.65, 0.012), (0.06, -2.65, 0.012), (0.06, 2.65, 0.012), (-0.06, 2.65, 0.012)], 'M_Road_Paint_Blue')
    return a


def lamp_square():
    """Lamp of the squares: green pole with bell-shaped lanterns on four curved arms, one higher in the middle."""
    a = Asset('SM_Lamp_Turin_B', PROPS, 6000)
    g = 'M_Metal_DarkGreen'
    a.lathe([(0.17, 0), (0.17, 0.06), (0.13, 0.12), (0.12, 0.8), (0.14, 0.84), (0.10, 0.92), (0.065, 1.1), (0.05, 4.5), (0.07, 4.53), (0.045, 4.6), (0.035, 5.0)],
            (0, 0, 0), g, seg=16)

    def lantern(x, y, z):
        a.lathe([(0.03, z - 0.12), (0.06, z - 0.05), (0.11, z), (0.12, z + 0.02)], (x, y, 0), g, seg=14)
        a.lathe([(0.115, z + 0.02), (0.19, z + 0.30)], (x, y, 0), 'M_Light_White', seg=14)
        a.lathe([(0.23, z + 0.30), (0.22, z + 0.33), (0.10, z + 0.40), (0.03, z + 0.43), (0.0, z + 0.47)], (x, y, 0), g, seg=14)
        a.lathe([(0.0, z + 0.30), (0.23, z + 0.30)], (x, y, 0), g, seg=14)
    lantern(0, 0, 5.08)
    for k in range(4):
        t = math.pi / 4 + math.pi / 2 * k
        c, s = math.cos(t), math.sin(t)
        a.tube([(0.04 * c, 0.04 * s, 4.05), (0.25 * c, 0.25 * s, 3.98), (0.46 * c, 0.46 * s, 4.08), (0.55 * c, 0.55 * s, 4.30), (0.55 * c, 0.55 * s, 4.42)],
               0.02, g, seg=7)
        lantern(0.55 * c, 0.55 * s, 4.5)
    return a.collide((0.3, 0.3, 5.0), (0, 0, 2.5))


def bench():
    a = Asset('SM_Bench_Turin', PROPS, 2000)
    g, wood = 'M_Metal_DarkGreen', 'M_Wood_Bench'
    for x in (-0.72, 0.72):
        a.tube([(x, -0.2, 0), (x, -0.19, 0.24), (x, -0.215, 0.405), (x, 0.0, 0.385), (x, 0.13, 0.40), (x, 0.19, 0.6), (x, 0.24, 0.84)],
               0.021, g, seg=7)
        a.tube([(x, 0.23, 0), (x, 0.15, 0.2), (x, 0.13, 0.40)], 0.021, g, seg=7)
        a.tube([(x, -0.2, 0.41), (x, -0.23, 0.56), (x, -0.17, 0.635), (x, 0.02, 0.645), (x, 0.2, 0.64)], 0.017, g, seg=7)
        for y in (-0.2, 0.23):
            a.box((0.09, 0.09, 0.015), (x, y, 0.0075), g)
    a.tube([(-0.72, 0.04, 0.2), (0.72, 0.04, 0.2)], 0.014, g, seg=6)
    for k, (y, z) in enumerate([(-0.2, 0.436), (-0.105, 0.425), (-0.01, 0.42), (0.085, 0.425)]):
        a.box((1.8, 0.082, 0.035), (0, y, z), wood, bevel=0.007, offset=(0.4 * k, 0))
    for k, (y, z) in enumerate([(0.165, 0.52), (0.19, 0.64), (0.215, 0.76)]):
        a.box((1.8, 0.03, 0.088), (0, y - 0.03, z), wood, bevel=0.007, rot=(-13, 0, 0), offset=(0.3 * k, 0.5))
    return a.collide((1.8, 0.5, 0.45), (0, 0, 0.225)).collide((1.8, 0.1, 0.45), (0, 0.2, 0.65))


def lamp():
    a = Asset('SM_Lamp_Turin_A', PROPS, 3000)
    m = 'M_Metal_DarkGreen'  # the dark green of Turin's poles
    a.lathe([(0.15, 0), (0.15, 0.05), (0.105, 0.09), (0.1, 0.95), (0.075, 1.02), (0.07, 1.05), (0.045, 6.7)], (0, 0, 0), m, seg=18)
    a.lathe([(0.052, 6.55), (0.062, 6.6), (0.062, 6.9), (0.045, 6.97), (0.0, 7.0)], (0, 0, 0), m, seg=16)
    a.box((0.09, 0.012, 0.3), (0, -0.1, 0.55), 'M_Metal_Black', bevel=0.004)  # inspection hatch
    a.tube([(0, 0, 6.72), (0, -0.25, 6.8), (0, -0.55, 6.84), (0, -0.8, 6.85)], [0.034, 0.032, 0.028, 0.026], m, seg=10)
    a.prism([(-0.76, 6.90), (-1.27, 6.885), (-1.3, 6.865), (-1.3, 6.84), (-0.76, 6.80)], 0.25, m, axis='x', bevel=0.012)
    a.box((0.2, 0.42, 0.01), (0, -1.04, 6.822), 'M_Light_White', rot=(-4.3, 0, 0))
    return a.collide((0.26, 0.26, 7.0), (0, 0, 3.5))


def stop_pole():
    a = Asset('SM_GTT_StopPole', PROPS, 1500)
    a.cyl(0.13, 0.02, (0, 0, 0.01), 'M_Metal_Grey', seg=16)
    a.cyl(0.034, 2.78, (0, 0, 1.40), 'M_Metal_Grey', seg=14)
    a.lathe([(0.036, 2.78), (0.03, 2.795), (0.0, 2.8)], (0, 0, 0), 'M_Metal_Grey', seg=14)
    # the 0.5 x 0.35 m sign: printed on both faces
    a.box((0.5, 0.03, 0.35), (0, -0.05, 2.55), 'M_Metal_Grey', bevel=0.006)
    for y, s in ((-0.0665, 1), (-0.0335, -1)):
        p = [(-0.24 * s, y, 2.382), (0.24 * s, y, 2.382), (0.24 * s, y, 2.718), (-0.24 * s, y, 2.718)]
        a.quad(p, 'M_Stop_Sign', uvs=[(0.01, 0.005), (0.49, 0.005), (0.49, 0.345), (0.01, 0.345)])
    for z in (2.45, 2.65, 1.25, 1.85):
        a.cyl(0.04, 0.025, (0, 0, z), 'M_Metal_Black', seg=12)
    a.box((0.32, 0.03, 0.74), (0, -0.05, 1.55), 'M_Metal_Grey', bevel=0.006)  # timetable case
    a.box((0.28, 0.006, 0.7), (0, -0.067, 1.55), 'M_Paint_White')
    for k in range(7):
        a.box((0.23, 0.002, 0.012), (0, -0.071, 1.28 + 0.085 * k), 'M_GTT_Blue')
    return a.collide((0.12, 0.12, 2.8), (0, 0, 1.4))


def shelter():
    a = Asset('SM_GTT_TramShelter', PROPS, 6000)
    m, g = 'M_Metal_Grey', 'M_Glass_Dark'
    for x in (-1.9, -0.633, 0.633, 1.9):
        a.box((0.07, 0.07, 2.42), (x, 0.66, 1.21), m, bevel=0.008)
    for x in (-1.9, 1.9):
        a.box((0.07, 0.07, 2.42), (x, -0.3, 1.21), m, bevel=0.008)
    # roof: a slightly arched shell with a blue edge
    rows = []
    for k in range(9):
        y = -0.8 + 1.6 * k / 8
        rows.append([(-2.0, y, 2.47 + 0.1 * math.sin(math.pi * k / 8)), (2.0, y, 2.47 + 0.1 * math.sin(math.pi * k / 8))])
    a.grid(rows, m, flip=True)
    a.grid([[(x, y, z - 0.03) for x, y, z in r] for r in rows], 'M_Paint_White')
    a.box((4.0, 0.04, 0.13), (0, -0.785, 2.44), 'M_GTT_Blue', bevel=0.01)
    a.box((4.0, 0.04, 0.13), (0, 0.785, 2.44), 'M_GTT_Blue', bevel=0.01)
    for x in (-1.985, 1.985):
        a.prism([(y, z) for y, z in [(-0.8, 2.38), (0.8, 2.38), (0.8, 2.47)] + [(-0.8 + 0.2 * k, 2.47 + 0.1 * math.sin(math.pi * k / 8)) for k in range(7, 0, -1)] + [(-0.8, 2.47)]],
                0.03, 'M_GTT_Blue', axis='x', at=(x, 0, 0))
    a.box((3.9, 0.03, 0.06), (0, -0.783, 2.6), 'M_Metal_Grey')
    # glass: three back panes and the left side, each with a white safety band; the advert case on the right side
    for x in (-1.267, 0, 1.267):
        a.box((1.16, 0.012, 1.95), (x, 0.66, 1.27), g)
        a.box((1.16, 0.016, 0.05), (x, 0.66, 1.45), 'M_Paint_White')
        for z in (0.28, 2.26):
            a.box((1.2, 0.04, 0.035), (x, 0.66, z), m)
    a.box((0.012, 0.86, 1.95), (-1.9, 0.18, 1.27), g)
    a.box((0.016, 0.86, 0.05), (-1.9, 0.18, 1.45), 'M_Paint_White')
    a.box((0.14, 0.9, 1.95), (1.9, 0.18, 1.2), m, bevel=0.012)
    for x in (1.826, 1.974):
        a.box((0.006, 0.78, 1.75), (x, 0.18, 1.2), 'M_Light_White')
    # bench
    a.box((2.3, 0.34, 0.05), (-0.35, 0.40, 0.46), 'M_Wood_Bench', bevel=0.01)
    for x in (-1.3, 0.6):
        a.box((0.06, 0.28, 0.44), (x, 0.42, 0.22), m, bevel=0.008)
    # the stop sign hanging from the front edge
    a.box((0.52, 0.04, 0.37), (-1.55, -0.79, 2.18), m, bevel=0.006)
    for y, s in ((-0.812, 1), (-0.768, -1)):
        p = [(-1.55 - 0.25 * s, y, 2.005), (-1.55 + 0.25 * s, y, 2.005), (-1.55 + 0.25 * s, y, 2.355), (-1.55 - 0.25 * s, y, 2.355)]
        a.quad(p, 'M_Stop_Sign', uvs=[(0, 0), (0.5, 0), (0.5, 0.35), (0, 0.35)])
    a.collide((3.9, 0.12, 2.4), (0, 0.66, 1.2)).collide((0.12, 1.0, 2.4), (-1.9, 0.18, 1.2)).collide((0.16, 1.0, 2.4), (1.9, 0.18, 1.2))
    return a.collide((2.3, 0.36, 0.48), (-0.35, 0.40, 0.24)).collide((4.0, 1.6, 0.2), (0, 0, 2.5))


def tree(name, seed, height, trunk, radius, crown_r, crown_z, bark, leaf, cards, card, openness):
    """A tree grown from a trunk, main branches and twigs, with leaf cards in the shell of an ellipsoid crown."""
    rnd = random.Random(seed)
    a = Asset(name, TREES, 20000)
    top = height * 0.9
    axis = []
    for k in range(9):
        t = k / 8
        axis.append(Vector((rnd.gauss(0, 0.05) * height * t * 0.35, rnd.gauss(0, 0.05) * height * t * 0.35, top * t)))
    axis[0] = Vector((0, 0, -0.15))
    axis[1].x *= 0.3
    axis[1].y *= 0.3
    radii = [radius * 1.35] + [radius * (1 - 0.88 * (k / 8) ** 0.9) for k in range(1, 9)]
    a.tube([tuple(p) for p in axis], radii, bark, seg=12)
    centre = Vector((0, 0, crown_z))
    a.crown = (tuple(centre), crown_r)

    def on_axis(z):
        t = max(0, min(0.999, z / top)) * 8
        return axis[int(t)].lerp(axis[int(t) + 1], t - int(t)), radii[int(t)]
    ends = []
    main = 13
    for i in range(main):
        z = trunk + (top * 0.93 - trunk) * (i / (main - 1)) ** 1.1
        p, r = on_axis(z)
        ang = i * 2.399 + rnd.uniform(-0.3, 0.3)
        # the branch reaches the shell of the crown
        d = Vector((math.cos(ang), math.sin(ang), rnd.uniform(0.35, 0.75) + 0.5 * i / main)).normalized()
        rel = p - centre
        qa = sum((d[k] / crown_r[k]) ** 2 for k in range(3))
        qb = 2 * sum(rel[k] * d[k] / crown_r[k] ** 2 for k in range(3))
        qc = sum((rel[k] / crown_r[k]) ** 2 for k in range(3)) - 1
        disc = max(0.0, qb * qb - 4 * qa * qc)
        reach = max(0.8, (-qb + math.sqrt(disc)) / (2 * qa)) * rnd.uniform(0.78, 0.95)
        pts = [p]
        for k in range(1, 5):
            t = k / 4
            pts.append(p + d * reach * t + Vector((rnd.gauss(0, 0.06), rnd.gauss(0, 0.06), 0.10 * t * t)) * reach)
        br = max(0.025, r * 0.55)
        a.tube([tuple(q) for q in pts], [br * (1 - 0.8 * k / 4) for k in range(5)], bark, seg=7)
        ends += pts[2:]
        for k in (1, 2, 3):
            for s in (-1, 1):
                q = pts[k].lerp(pts[k + 1], rnd.random())
                side = (d.cross(Vector((0, 0, 1))).normalized() * s + d * 0.7 + Vector((0, 0, rnd.uniform(0.0, 0.7)))).normalized()
                e = q + side * reach * rnd.uniform(0.25, 0.5)
                a.tube([tuple(q), tuple(q.lerp(e, 0.5) + Vector((0, 0, 0.05))), tuple(e)], [br * 0.38, br * 0.25, br * 0.1], bark, seg=5)
                ends += [e, q.lerp(e, 0.6)]
    n = 0
    while n < cards:
        if rnd.random() < 0.55:
            base = rnd.choice(ends) + Vector((rnd.gauss(0, 0.35), rnd.gauss(0, 0.35), rnd.gauss(0, 0.3)))
        else:
            v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * rnd.uniform(openness, 1.0) ** 0.5
            base = centre + Vector([v[k] * crown_r[k] for k in range(3)])
        rel = base - centre
        q = sum((rel[k] / crown_r[k]) ** 2 for k in range(3))
        lump = 0.92 + 0.24 * math.sin(rel.x * 1.9 + seed) + 0.24 * math.sin(rel.y * 2.2 + 2 * seed) + 0.2 * math.sin(rel.z * 1.7 + 3 * seed)
        lump = (lump + rnd.gauss(0, 0.12)) * (1.25 if n % 9 == 0 else 1.0)
        if q > lump or base.z < trunk * 0.92:
            continue
        out = (rel.normalized() + Vector((rnd.gauss(0, 0.45), rnd.gauss(0, 0.45), rnd.gauss(0, 0.45) + 0.1))).normalized()
        m = out.to_track_quat('Z', 'Y').to_matrix() @ Matrix.Rotation(rnd.uniform(0, 6.283), 3, 'Z')
        s = card * rnd.uniform(0.75, 1.25)
        x, y, z = m.col[0] * s / 2, m.col[1] * s / 2, m.col[2] * s * 0.16
        # a card folded along its middle: two quads
        l0, l1, c0, c1, r0, r1 = base - x - y - z, base - x + y - z, base - y, base + y, base + x - y - z, base + x + y - z
        a.quad([tuple(l0), tuple(c0), tuple(c1), tuple(l1)], leaf, uvs=[(0, 0), (0.5, 0), (0.5, 1), (0, 1)])
        a.quad([tuple(c0), tuple(r0), tuple(r1), tuple(c1)], leaf, uvs=[(0.5, 0), (1, 0), (1, 1), (0.5, 1)])
        n += 1
    return a.collide((radius * 1.9, radius * 1.9, trunk), (0, 0, trunk / 2))


def trees():
    lime = dict(bark='M_Bark_Tilia', leaf='M_Leaves_Tilia', openness=0.35)
    return [
        tree('SM_Tree_Tilia_A', 3, 10.0, 2.4, 0.19, (2.75, 2.75, 3.95), 6.1, cards=1500, card=0.95, **lime),
        tree('SM_Tree_Tilia_B', 11, 9.6, 2.7, 0.17, (2.45, 2.6, 3.55), 6.1, cards=1300, card=0.95, **lime),
        tree('SM_Tree_Platanus_A', 7, 14.0, 4.0, 0.32, (4.7, 4.5, 4.9), 9.1, 'M_Bark_Platanus', 'M_Leaves_Platanus', 2300, 1.25, 0.25),
    ]


def main():
    nt.reset()
    a = [arrow().export().place()]
    nt.studio((0, 0, 1), (-2.6, -4.2, 3.2), 50)
    nt.render(nt.ART / 'renders' / 'A0_Calibration_Arrow.jpg', (900, 700), 16)
    nt.save('SM_Calibration_Arrow')

    nt.reset()
    makers = (dumpster, bin_street, bench, lamp, stop_pole, shelter, lamp_square, toret, bollard, barrier, traffic_light, stripe, blue_line, dash)
    props = [f().export() for f in makers]
    spots = ((-3.6, 0), (-1.9, 0), (0, 0), (1.7, 0.3), (2.7, 0), (5.6, 0.6), (8.7, 0.4), (9.7, 0), (10.6, 0), (12.1, 0), (-5.2, 0.3), (-5.6, -2.6), (-6.4, -2.0), (-7.0, -2.0))
    for p, (x, y) in zip(props, spots):
        p.place((x, y, 0))
    nt.studio((3.4, 0, 1.6), (3.4, -18.5, 2.0), 36)
    nt.render(nt.ART / 'renders' / 'A2_Street_Furniture.jpg', (1700, 750), 20)
    nt.camera((0.2, 0, 0.45), (-2.2, -2.9, 1.35), 40)
    nt.render(nt.ART / 'renders' / 'A2_Bench_Bin.jpg', (1000, 700), 20)
    nt.camera((10.3, 0, 0.6), (9.0, -3.4, 1.3), 38)
    nt.render(nt.ART / 'renders' / 'A2_Toret_Barrier.jpg', (1000, 700), 20)
    nt.save('Street_Furniture')

    nt.reset()
    grown = [t.export() for t in trees()]
    for t, x in zip(grown, (-7, 0, 9)):
        t.place((x, 0, 0))
    nt.studio((1.5, 0, 6.2), (-2, -27, 2.2), 32)
    nt.render(nt.ART / 'renders' / 'A2_Trees.jpg', (1500, 900), 24)
    nt.save('Trees')
    nt.write_qa('A0_A2', a + props + grown)


if __name__ == '__main__':
    main()
