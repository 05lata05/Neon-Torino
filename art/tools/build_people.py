"""Passers-by (A6): four people, each made of a trunk with the head, one leg and one arm.

    blender --background --python art/tools/build_people.py      (or plain Python with bpy)

The code uses the leg and the arm twice and swings them from the hip and the shoulder: walking without a skeleton, good
enough for people seen from a car or across the street. Invented: everything; no real person is portrayed.
Measures are for someone 1.75 m tall, then scaled: hips 0.90 m, shoulders 1.40 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)
from mathutils import Matrix  # noqa: E402

import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

HIP, SHOULDER = (0.095, 0.90), (0.198, 1.40)
SKIN, SHOE = 'M_Skin', 'M_Rubber_Black'


class Body(Asset):
    def __init__(self, name, height):
        super().__init__(name, 'People', 6000, collision=False)
        self.k = height / 1.75

    def _add(self, src, mat, matrix=None, **kw):
        s = Matrix.Scale(self.k, 4)
        return super()._add(src, mat, s if matrix is None else s @ matrix, **kw)

    def loft(self, rings, mat, seg=16, power=2.4, cap=True):
        """A smooth skin through horizontal rings: (centre x, centre y, half width, half depth, z)."""
        def ring(cx, cy, rx, ry, z):
            out = []
            for i in range(seg + 1):
                t = 2 * math.pi * i / seg
                c, s = math.cos(t), math.sin(t)
                out.append((cx + rx * math.copysign(abs(c) ** (2 / power), c), cy + ry * math.copysign(abs(s) ** (2 / power), s), z))
            return out
        rows = [ring(*r) for r in rings]
        if cap:
            a, b = rings[0], rings[-1]
            rows = [[(a[0], a[1], a[4])] * (seg + 1)] + rows + [[(b[0], b[1], b[4])] * (seg + 1)]
        return self.grid(rows, mat, flip=rings[-1][4] < rings[0][4])


def head(a, hair, hat=None, long_hair=False):
    a.loft([(0, 0.0, 0.052, 0.055, 1.43), (0, -0.004, 0.050, 0.054, 1.50)], SKIN, seg=12, cap=False)
    a.loft([(0, -0.030, 0.030, 0.030, 1.505), (0, -0.022, 0.056, 0.066, 1.535), (0, -0.012, 0.068, 0.083, 1.58), (0, -0.006, 0.073, 0.092, 1.635),
            (0, 0.0, 0.070, 0.090, 1.685), (0, 0.004, 0.052, 0.068, 1.725), (0, 0.006, 0.018, 0.025, 1.745)], SKIN, seg=18, power=2.1)
    a.box((0.022, 0.030, 0.042), (0, -0.104, 1.610), SKIN, bevel=0.010, seg=2)
    for s in (-1, 1):
        a.box((0.016, 0.030, 0.045), (s * 0.076, 0.005, 1.615), SKIN, bevel=0.007, seg=2)
        a.box((0.020, 0.006, 0.009), (s * 0.028, -0.0925, 1.640), 'M_Metal_Black', bevel=0.002)
        a.box((0.030, 0.006, 0.006), (s * 0.028, -0.0945, 1.660), hair, bevel=0.002)
    a.box((0.040, 0.006, 0.007), (0, -0.0875, 1.562), 'M_Cloth_Wine', bevel=0.002)
    # hair: a cap a little larger than the skull, open on the face
    a.loft([(0, 0.030, 0.079, 0.075, 1.575 if not long_hair else 1.47), (0, 0.026, 0.083, 0.082, 1.64), (0, 0.012, 0.082, 0.096, 1.690),
            (0, 0.006, 0.066, 0.083, 1.735), (0, 0.006, 0.025, 0.034, 1.760)], hair, seg=18, power=2.1)
    if hat:
        a.loft([(0, 0.0, 0.125, 0.145, 1.683), (0, 0.0, 0.127, 0.147, 1.692)], hat, seg=22, power=2.0)
        a.loft([(0, 0.0, 0.086, 0.104, 1.69), (0, 0.0, 0.080, 0.098, 1.775), (0, 0.0, 0.060, 0.078, 1.790)], hat, seg=20, power=2.0)


def trunk(a, top, trousers, coat=False, belly=0.0):
    a.loft([(0, 0.005, 0.155, 0.105, 0.86), (0, 0.005, 0.172, 0.118, 0.93), (0, 0.0, 0.165, 0.112, 1.01)], trousers, power=2.6)
    b = belly
    rings = [(0, 0.0, 0.160 + b * 0.5, 0.112 + b, 1.02), (0, 0.0, 0.162, 0.108 + b * 0.8, 1.12), (0, 0.0, 0.182, 0.118 + b * 0.3, 1.25),
             (0, 0.0, 0.196, 0.118, 1.34), (0, 0.004, 0.178, 0.100, 1.42), (0, 0.004, 0.110, 0.078, 1.462), (0, 0.0, 0.062, 0.064, 1.49)]
    if coat:
        rings = [(0, 0.01, 0.205, 0.150 + b, 0.62), (0, 0.006, 0.192, 0.136 + b, 0.82), (0, 0.0, 0.180, 0.124 + b, 1.0)] + rings[1:]
    else:
        rings = [(0, 0.004, 0.182, 0.126 + b, 0.92)] + rings
    a.loft(rings, top, power=2.6)
    # front opening, collar, buttons
    z0 = 0.64 if coat else 0.93
    a.box((0.012, 0.004, 1.36 - z0), (0, -0.128 - b * 0.7, (z0 + 1.36) / 2), 'M_Metal_Black', rot=(-1.0, 0, 0))
    a.loft([(0, 0.002, 0.078, 0.080, 1.455), (0, -0.002, 0.070, 0.074, 1.515)], top, seg=14, cap=False)


def leg(name, height, trousers, wide=1.0):
    a = Body(name, height)
    a.budget = 1500
    z = HIP[1]
    a.loft([(0, 0.0, 0.082 * wide, 0.092 * wide, 0.05), (0, 0.0, 0.080 * wide, 0.090 * wide, -0.08), (0, -0.004, 0.066 * wide, 0.074 * wide, -0.30),
            (0, -0.004, 0.056 * wide, 0.062 * wide, -0.45), (0, 0.006, 0.054 * wide, 0.060 * wide, -0.60), (0, 0.006, 0.047 * wide, 0.053 * wide, -0.80),
            (0, 0.002, 0.050 * wide, 0.058 * wide, 0.085 - z)], trousers, seg=12)
    a.loft([(0, -0.045, 0.046, 0.135, 0.075 - z), (0, -0.050, 0.050, 0.142, 0.030 - z), (0, -0.050, 0.050, 0.143, 0.004 - z)], SHOE, seg=14, power=2.6)
    a.loft([(0, 0.02, 0.042, 0.056, 0.110 - z), (0, 0.0, 0.046, 0.085, 0.070 - z)], SHOE, seg=12)
    return a


def arm(name, height, sleeve):
    a = Body(name, height)
    a.budget = 1500
    a.loft([(-0.020, 0, 0.034, 0.044, 0.030), (-0.004, 0, 0.050, 0.058, 0.0), (0.002, 0, 0.048, 0.054, -0.10), (0.006, 0, 0.042, 0.046, -0.26),
            (0.006, -0.012, 0.038, 0.042, -0.34), (0.004, -0.035, 0.034, 0.038, -0.50), (0.002, -0.045, 0.034, 0.038, -0.545)], sleeve, seg=10)
    a.loft([(0.002, -0.048, 0.020, 0.028, -0.535), (0.0, -0.055, 0.022, 0.042, -0.60), (-0.002, -0.066, 0.017, 0.036, -0.67), (-0.002, -0.072, 0.010, 0.020, -0.715)],
           SKIN, seg=10)
    return a


def people():
    out = []
    a = Body('SM_Person_A', 1.78)  # long coat, scarf
    trunk(a, 'M_Cloth_Navy', 'M_Cloth_Grey', coat=True)
    head(a, 'M_Hair_Dark')
    a.loft([(0, -0.004, 0.092, 0.095, 1.44), (0, -0.006, 0.090, 0.094, 1.50)], 'M_Cloth_Wine', seg=14, cap=False)
    a.box((0.075, 0.02, 0.26), (0.05, -0.122, 1.32), 'M_Cloth_Wine', bevel=0.008)
    out.append((a, leg('SM_Person_A_Leg', 1.78, 'M_Cloth_Grey'), arm('SM_Person_A_Arm', 1.78, 'M_Cloth_Navy'), 1.78))
    b = Body('SM_Person_B', 1.68)  # beige jacket, long hair, handbag
    trunk(b, 'M_Cloth_Beige', 'M_Denim')
    head(b, 'M_Hair_Dark', long_hair=True)
    b.box((0.09, 0.26, 0.20), (0.245, 0.02, 0.92), 'M_Cloth_Wine', bevel=0.02, seg=2)
    b.tube([(0.235, -0.09, 1.02), (0.215, -0.06, 1.25), (0.165, 0.0, 1.46), (0.20, 0.06, 1.25), (0.235, 0.11, 1.02)], 0.008, 'M_Cloth_Wine', seg=5)
    out.append((b, leg('SM_Person_B_Leg', 1.68, 'M_Denim', 0.92), arm('SM_Person_B_Arm', 1.68, 'M_Cloth_Beige'), 1.68))
    c = Body('SM_Person_C', 1.72)  # sweater, backpack
    trunk(c, 'M_Cloth_Green', 'M_Denim')
    head(c, 'M_Hair_Dark')
    c.box((0.30, 0.15, 0.42), (0, 0.185, 1.20), 'M_Cloth_Grey', bevel=0.045, seg=3)
    c.box((0.22, 0.05, 0.20), (0, 0.27, 1.11), 'M_Cloth_Grey', bevel=0.02, seg=2)
    for s in (-1, 1):
        c.tube([(s * 0.11, 0.12, 1.40), (s * 0.115, 0.0, 1.475), (s * 0.12, -0.11, 1.36), (s * 0.13, -0.115, 1.18), (s * 0.15, 0.10, 1.04)], 0.014, 'M_Cloth_Grey', seg=6)
    out.append((c, leg('SM_Person_C_Leg', 1.72, 'M_Denim'), arm('SM_Person_C_Arm', 1.72, 'M_Cloth_Green'), 1.72))
    d = Body('SM_Person_D', 1.66)  # elderly, hat, jacket
    trunk(d, 'M_Cloth_Grey', 'M_Cloth_Beige', belly=0.03)
    head(d, 'M_Hair_Grey', hat='M_Cloth_Green')
    out.append((d, leg('SM_Person_D_Leg', 1.66, 'M_Cloth_Beige', 1.05), arm('SM_Person_D_Arm', 1.66, 'M_Cloth_Grey'), 1.66))
    return out


def pose(person, at, swing):
    """Places a person mid-step, as the code does: legs and arms turned around hip and shoulder."""
    body, lg, ar, height = person
    k = height / 1.75
    body.place(at)
    for s in (-1, 1):
        for part, (x, z), angle in ((lg, HIP, swing * s), (ar, SHOULDER, -swing * 0.8 * s)):
            for ob in part._objects(False):
                m = Matrix.Translation((at[0] + s * x * k, at[1], at[2] + z * k)) @ Matrix.Rotation(math.radians(angle), 4, 'X')
                ob.matrix_world = m @ (Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else Matrix.Identity(4))
                bpy.context.scene.collection.objects.link(ob)


def main():
    nt.reset()
    group = people()
    for body, lg, ar, _h in group:
        for part in (body, lg, ar):
            part.export()
    for i, person in enumerate(group):
        pose(person, (i * 0.95 - 1.4, 0.15 * (i % 2), 0), 24 if i % 2 else -20)
    nt.studio((0, 0, 0.95), (-1.9, -4.9, 1.6), 45)
    nt.render(nt.ART / 'renders' / 'A6_People.jpg', (1200, 850), 20)
    nt.save('People')
    nt.write_qa('A6_People', [p for g in group for p in g[:3]])


if __name__ == '__main__':
    main()
