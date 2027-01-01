"""Children (A6): four invented pupils of about eight, 1.28 m tall, in the same nine parts as the adults of build_people.py.

    blender --background --python art/tools/build_children.py      (-- draft [letters] [faces]: small quick pictures, no export)

I and K are girls, J and L boys; I and L wear the school smock (grembiule). Invented: everything; no real person is
portrayed. Limbs come from `build_people.py`, shorter; head and trunk are made here, because a child is not a small adult:
the head is a sixth of the height, the skull large over a short round face, the shoulders narrow, the belly round.
Measures are in the units of the adults (someone 1.75 m tall), then scaled by 1.28 / 1.75: hips 0.84, knees 0.44,
shoulders 1.34 (0.150 from the middle), elbow 0.265 below; `City/WalkingBody.cpp` has the same numbers.
"""
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402

import build_people as people  # noqa: E402
import nt_art as nt  # noqa: E402
from build_people import Body, arm, front, leg, strands  # noqa: E402
from clay import bone, both, carve, chain, column, ell, folds, grow, half, melt, mirror  # noqa: E402

HEIGHT = 1.28
HIP, SHOULDER = (0.080, 0.84), (0.150, 1.34)
THIGH, UPPER, FORE = 0.40, 0.265, 0.225
CHIN, BIG = 1.443, 1.27                    # where the chin is, and how much larger than an adult's the head is
SEAT = 9.0                                 # hip joint above a chair, cm of the adults' units


class Child(Body):
    """The head is modelled at the measures of the adults' one (chin 1.515, top 1.745), then put in its place."""
    frame = None

    def _add(self, src, mat, matrix=None, **kw):
        if self.frame is not None:
            matrix = self.frame if matrix is None else self.frame @ matrix
        return super()._add(src, mat, matrix, **kw)


# ---- head ----

EYE = (0.0325, -0.0720, 1.6150)


def skull(who):
    w = who.get('face', 1.0)
    face = melt(0.034, ell((0, 0.014, 1.664), (0.077, 0.094, 0.082)), ell((0, -0.024, 1.604), (0.063 * w, 0.063, 0.076)), ell((0, -0.030, 1.556), (0.045 * w, 0.046, 0.036)))
    face = melt(0.026, face, mirror(ell((0.036 * w, -0.052, 1.580), (0.027, 0.027, 0.025))), ell((0, -0.064, 1.535), (0.017, 0.016, 0.013)))
    face = carve(face, 0.016, mirror(ell((EYE[0], -0.102, EYE[2] + 0.001), (0.018, 0.018, 0.013))))
    x, y, z = EYE
    lids = mirror(carve(ell((x, y, z), (0.0158, 0.0152, 0.0150)), 0.002, ell((x + 0.0004, y - 0.0175, z - 0.0004), (0.0138, 0.020, 0.0068))))
    face = melt(0.005, face, lids)
    nose = who.get('nose', 1.0)
    face = melt(0.012, face, bone((0, -0.080, 1.622), (0, -0.092, 1.598), 0.0055, 0.0075), ell((0, -0.0965, 1.5935), (0.0088 * nose, 0.0082, 0.0076)), mirror(ell((0.0085 * nose, -0.0895, 1.5915), (0.0056, 0.0070, 0.0054))))
    face = carve(face, 0.003, mirror(ell((0.0050, -0.0940, 1.5855), (0.0026, 0.0040, 0.0026))))
    face = melt(0.014, face, ell((0, -0.0765, 1.563), (0.021, 0.011, 0.013)))
    ear = carve(ell((0.0790, 0.012, 1.612), (0.0095, 0.017, 0.026)), 0.005, ell((0.0880, 0.007, 1.615), (0.0062, 0.0100, 0.017)))
    return melt(0.020, melt(0.006, face, mirror(ear)), bone((0, 0.014, 1.425), (0, 0.008, 1.56), 0.0400, 0.0380))


def mouth(y):
    """The line of a closed mouth, its corners a little up."""
    return [(-0.0185, 0, y + 0.0022), (-0.009, 0, y - 0.0002), (0, 0, y - 0.0006), (0.009, 0, y - 0.0002), (0.0185, 0, y + 0.0022)]


def head(a, who):
    k = BIG
    a.frame = Matrix.Translation((0, 0.004, CHIN)) @ Matrix.Scale(k, 4) @ Matrix.Translation((0, 0, -1.515))
    s = skull(who)
    line = front(chain(mouth(1.5635), [0.0007] * 5, k=0.001))
    a.clay(carve(s, 0.002, both(line, lambda p: np.abs(s(p)) - 0.0015, 0.001)), who['skin'], (-0.10, -0.125, 1.43), (0.10, 0.12, 1.76), 0.0028, 4800)
    low = [(x, 0, z - 0.0022) for x, _, z in mouth(1.5635)[1:4]]
    high = [(x, 0, z + 0.0016) for x, _, z in mouth(1.5635)[1:4]]
    lips = melt(0.0012, front(chain([mouth(1.5635)[0], *high, mouth(1.5635)[4]], [0.0005, 0.0012, 0.0014, 0.0012, 0.0005], k=0.001)), front(chain(low, [0.0009, 0.0018, 0.0009], k=0.001)))
    a.clay(both(lips, grow(s, 0.0006), 0.001), 'M_Lips', (-0.023, -0.100, 1.552), (0.023, -0.060, 1.574), 0.0010, 400)
    x, y, z = EYE
    for side in (-1, 1):
        c = (side * x, y, z)
        a.clay(ell(c, (0.0134,) * 3), 'M_Eye_White', (c[0] - 0.015, y - 0.015, z - 0.015), (c[0] + 0.015, y + 0.015, z + 0.015), 0.0028, 200)
        # iris and pupil: lenses on the ball, a little inwards
        for r, out, mat in ((0.0078, 0.0004, who['eye']), (0.0039, 0.0008, 'M_Rubber_Black')):
            at = (side * (x - 0.0006), y, z + 0.0002)
            disc = both(ell(c, (0.0134 + out,) * 3), lambda p, at=at, r=r: np.hypot(p[:, 0] - at[0], p[:, 2] - at[2]) - r, 0.0004)
            a.clay(both(disc, half(1, y - 0.008, -1), 0.0004), mat, (at[0] - 0.009, y - 0.016, z - 0.009), (at[0] + 0.009, y - 0.007, z + 0.009), 0.0011, 170)
        a.clay(ell((at[0] + 0.0024, y - 0.0134, z + 0.0032), (0.0011, 0.0010, 0.0011)), 'M_Eye_White', (at[0], y - 0.016, z + 0.001), (at[0] + 0.005, y - 0.011, z + 0.006), 0.0007, 40)
    brow = mirror(front(chain([(0.018, 0, 1.6425), (0.031, 0, 1.6440), (0.046, 0, 1.6390)], [0.0013, 0.0019, 0.0007])))
    a.clay(both(brow, grow(s, 0.0010), 0.0008), who['hair'], (-0.055, -0.110, 1.632), (0.055, -0.040, 1.652), 0.0012, 380)
    hairdo(a, who)
    a.frame = None


def hairdo(a, who):
    style, hair = who['style'], who['hair']
    cap = melt(0.02, ell((0, 0.017, 1.668), (0.086, 0.102, 0.092)), ell((0, 0.036, 1.606), (0.074, 0.073, 0.068)))
    ears = both(mirror(ell((0.088, 0.004, 1.604), (0.030, 0.026, 0.040))), half(2, 1.40, 1))
    neck = ell((0, -0.06, 1.505), (0.10, 0.100, 0.060))
    box = ((-0.14, -0.13, 1.44), (0.14, 0.20, 1.82))
    if style == 'bunches':                 # parted in the middle, tied at the sides
        cap = carve(cap, 0.008, mirror(ell((0.016, -0.110, 1.614), (0.060, 0.080, 0.072))), ears, neck)
        cap = carve(cap, 0.006, lambda p: np.maximum(np.abs(p[:, 0]) - 0.0008, 1.70 - p[:, 2]))
        tail = chain([(0.074, 0.046, 1.640), (0.104, 0.050, 1.632), (0.122, 0.046, 1.590), (0.120, 0.038, 1.535), (0.110, 0.030, 1.490)], [0.014, 0.020, 0.026, 0.021, 0.006], k=0.02)
        cap = melt(0.006, cap, mirror(tail))
        for s in (-1, 1):
            c, u, v = np.array((s * 0.092, 0.048, 1.636)), np.array((0, 1.0, 0)), np.array((s * 0.25, 0, 0.97))
            a.tube([tuple(c + 0.0195 * (math.cos(t) * u + math.sin(t) * v)) for t in [2 * math.pi * i / 14 for i in range(14)]], 0.0062, 'M_Cloth_Red', seg=7, closed=True)
    elif style == 'mop':                   # short, a tuft to one side
        cap = carve(cap, 0.008, ell((0, -0.110, 1.604), (0.073, 0.078, 0.064)), ears, neck)
        locks = [chain([(x0, -0.040, 1.728), (x0 + 0.010, -0.078, 1.704), (x0 + 0.022, -0.096, top)], [0.022, 0.017, 0.005], k=0.014) for x0, top in ((-0.050, 1.668), (-0.032, 1.660), (-0.010, 1.664), (0.014, 1.668), (0.034, 1.676))]
        cap = melt(0.014, cap, *locks)
    elif style == 'bowl':                  # a straight fringe
        cap = melt(0.01, cap, ell((0, -0.030, 1.680), (0.080, 0.066, 0.052)))
        cap = carve(cap, 0.005, both(ell((0, -0.110, 1.600), (0.074, 0.085, 0.095)), half(2, 1.6565, -1), 0.004), ears, neck)
    if style == 'puffs':                   # two puffs of curls
        cap = carve(cap, 0.008, ell((0, -0.110, 1.616), (0.071, 0.080, 0.074)), ears, neck)
        cap = melt(0.006, cap, mirror(ell((0.088, 0.030, 1.722), (0.044, 0.044, 0.044))))

        def curls(p, base=cap):
            q = np.clip((np.abs(p[:, 0]) - 0.055) / 0.02, 0.35, 1)
            return base(p) - 0.0040 * q * np.sin(p[:, 0] * 300) * np.sin(p[:, 1] * 280 + 1) * np.sin(p[:, 2] * 290)
        a.clay(curls, hair, *box, 0.0032, 6000)
        for s in (-1, 1):                  # the ties
            c, u, v = np.array((s * 0.062, 0.024, 1.706)), np.array((0, 1.0, 0)), np.array((-s * 0.5, 0, 0.87))
            a.tube([tuple(c + 0.029 * (math.cos(t) * u + math.sin(t) * v)) for t in [2 * math.pi * i / 16 for i in range(16)]], 0.0055, 'M_Cloth_Red', seg=6, closed=True)
    else:
        a.clay(strands(cap, 0.0012, 34), hair, *box, 0.0032, 5000)
    if who.get('glasses'):
        x, y, z = EYE
        at = [2 * math.pi * i / 18 for i in range(18)]
        for s in (-1, 1):
            a.tube([(s * x + 0.0205 * math.cos(t), y - 0.0235 - 0.003 * abs(math.sin(t)), z + 0.0185 * math.sin(t)) for t in at], 0.0019, who['glasses'], seg=6, closed=True)
            a.tube([(s * (x + 0.0200), y - 0.0235, z + 0.004), (s * 0.072, -0.066, z + 0.006), (s * 0.0835, -0.020, z + 0.006), (s * 0.0845, 0.016, z + 0.004)], 0.0016, who['glasses'], seg=5)
        a.tube([(-0.0125, y - 0.0245, z + 0.004), (0, y - 0.0275, z + 0.0065), (0.0125, y - 0.0245, z + 0.004)], 0.0018, who['glasses'], seg=5)


# ---- trunk ----

def trunk(a, who):
    side = SHOULDER[0]
    pelvis = melt(0.03, column([(0, 0.006, 0.112, 0.078, 0.772), (0, 0.008, 0.142, 0.102, 0.83), (0, 0.004, 0.137, 0.097, 0.92), (0, 0, 0.126, 0.090, 1.0)], 2.3), mirror(ell((0.058, 0.044, 0.845), (0.066, 0.056, 0.070))))
    a.clay(folds(pelvis, 0.0022, seed=3), who['legs'], (-0.18, -0.14, 0.76), (0.18, 0.15, 1.0), 0.0065, 1500)
    torso = column([(0, 0.004, 0.146, 0.104, 0.86), (0, -0.002, 0.138, 0.104, 0.95), (0, -0.004, 0.134, 0.103, 1.05), (0, 0.0, 0.136, 0.099, 1.16), (0, 0.004, 0.138, 0.094, 1.26), (0, 0.009, 0.112, 0.078, 1.345), (0, 0.012, 0.064, 0.056, 1.400)], 2.3)
    torso = melt(0.035, torso, mirror(bone((0.034, 0.012, 1.376), (side - 0.014, 0.006, 1.328), 0.036, 0.037)))
    kind, cloth = who['top'], who['cloth']
    hem, thick, flare = {'smock': (0.765, 0.011, 0.016), 'hoodie': (0.815, 0.012, 0.012), 'sweater': (0.822, 0.008, 0.006)}[kind]
    shell = melt(0.02, grow(torso, thick), column([(0, 0.004, 0.150 + flare, 0.114 + flare, hem - 0.05), (0, 0.003, 0.147 + flare * 0.7, 0.110 + flare * 0.7, hem + 0.08), (0, 0, 0.138, 0.104, 1.02)], 2.4))
    hole = bone((0, 0.006, 1.34), (0, -0.006, 1.52), 0.050, 0.066)
    shell = carve(shell, 0.006, hole)
    waist = lambda p: np.exp(-((p[:, 2] - (0.90 if kind == 'smock' else 0.96)) / 0.10) ** 2) * 0.8 + 0.25  # noqa: E731
    cloak = folds(shell, 0.0032, waist, seed=ord(who['name']))
    if kind == 'smock':                    # the line where it is buttoned
        cloak = carve(cloak, 0.003, both(lambda p: np.abs(p[:, 0] - 0.014) - 0.0012, both(grow(shell, 0.004), half(1, 0, -1)), 0.001))
    a.clay(both(cloak, half(2, hem, 1), 0.006), cloth, (-0.23, -0.20, hem - 0.01), (0.23, 0.19, 1.46), 0.0052, 4800)
    # inside the neck of the clothes
    a.clay(both(both(melt(0.02, grow(torso, 0.001), bone((0, 0.012, 1.36), (0, 0.008, 1.44), 0.053, 0.051)), half(2, 1.33, 1)), half(2, 1.402, -1)), who.get('under', cloth), (-0.10, -0.10, 1.32), (0.10, 0.10, 1.41), 0.005, 500)

    def face_of(x, z):                     # how far forwards the cloth is there
        return next(y for y in np.arange(-0.22, 0, 0.0005) if shell(np.array([[x, y, z]]))[0] < 0)
    if kind == 'smock':                    # a round white collar, white buttons, a pocket
        disc = both(ell((0, -0.004, 1.392), (0.112, 0.104, 0.062)), grow(shell, 0.0065), 0.003)
        gap = lambda p: np.maximum(np.abs(p[:, 0]) - 0.004 - np.maximum(1.375 - p[:, 2], 0) * 0.5, p[:, 1])  # noqa: E731
        a.clay(carve(disc, 0.003, gap, grow(shell, -0.004), bone((0, 0.006, 1.34), (0, -0.006, 1.52), 0.049, 0.065)), 'M_Cloth_White', (-0.12, -0.12, 1.31), (0.12, 0.12, 1.43), 0.0040, 1400)
        for z in (1.26, 1.16, 1.06, 0.96, 0.86):
            a.cyl(0.0085, 0.005, (0, face_of(0, z) - 0.001, z), 'M_Cloth_White', axis='y', seg=12)
        pocket = both(grow(shell, 0.0035), lambda p: np.maximum(np.maximum(np.abs(p[:, 0] - 0.072) - 0.034, np.abs(p[:, 2] - 0.925) - 0.040), p[:, 1]), 0.004)
        a.clay(mirror(pocket), cloth, (-0.12, -0.16, 0.875), (0.12, -0.05, 0.975), 0.0045, 700)
    elif kind == 'sweater':
        ring = [(0.058 * math.cos(t), 0.006 + 0.058 * math.sin(t), 1.408 + 0.009 * math.sin(t)) for t in [2 * math.pi * i / 22 for i in range(22)]]
        a.tube(ring, 0.0100, cloth, seg=8, closed=True)
        band = lambda z0, z1, out: both(grow(shell, out), both(half(2, z0, 1), half(2, z1, -1)), 0.003)  # noqa: E731
        a.clay(band(0.814, 0.852, 0.0045), cloth, (-0.19, -0.17, 0.807), (0.19, 0.17, 0.862), 0.006, 800)
        a.clay(band(1.125, 1.165, 0.0042), who['stripe'], (-0.19, -0.16, 1.115), (0.19, 0.16, 1.175), 0.005, 800)
    else:                                  # the hood lies on the back
        hood = carve(melt(0.03, mirror(chain([(0.030, -0.064, 1.358), (0.064, -0.008, 1.394), (0.052, 0.078, 1.390)], [0.016, 0.023, 0.030])), ell((0, 0.094, 1.358), (0.076, 0.042, 0.056))), 0.012, ell((0, 0.050, 1.440), (0.048, 0.058, 0.046)),
                     bone((0, 0.006, 1.34), (0, -0.006, 1.52), 0.046, 0.062))
        a.clay(folds(hood, 0.0018, seed=9), cloth, (-0.11, -0.10, 1.28), (0.11, 0.16, 1.45), 0.0045, 1600)
        pouch = both(grow(shell, 0.0055), lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 0.095 + np.maximum(p[:, 2] - 0.945, 0) * 0.6, np.abs(p[:, 2] - 0.945) - 0.055), p[:, 1]), 0.006)
        a.clay(pouch, cloth, (-0.12, -0.17, 0.88), (0.12, -0.04, 1.01), 0.0045, 800)
        for s in (-1, 1):
            a.tube([(s * 0.029, face_of(s * 0.029, z) - 0.003, z) for z in (1.345, 1.30, 1.25, 1.215)], 0.0028, 'M_Cloth_White', seg=5)


# ---- the four ----

LIMBS = dict(height=HEIGHT, hip=HIP[1], thigh=THIGH, upper=UPPER, fore=FORE, foot=1.13, fem=0.6, wide=0.88, cuff=0.050)
WHO = [
    dict(LIMBS, name='I', girl=True, skin='M_Skin_Fair', hair='M_Hair_Blond', eye='M_Denim', style='bunches', top='smock', cloth='M_Cloth_Sky', under='M_Cloth_White', legs='M_Denim', shoe='M_Cloth_White', sole='M_Cloth_White'),
    dict(LIMBS, name='J', skin='M_Skin', hair='M_Hair_Dark', eye='M_Hair_Brown', style='mop', top='hoodie', cloth='M_Cloth_Green', under='M_Cloth_White', legs='M_Denim', shoe='M_Cloth_Red', sole='M_Cloth_White', face=1.02),
    dict(LIMBS, name='K', girl=True, skin='M_Skin_Dark', hair='M_Hair_Dark', eye='M_Hair_Brown', style='puffs', top='sweater', cloth='M_Cloth_Red', stripe='M_Cloth_White', legs='M_Cloth_Navy', shoe='M_Cloth_Sky', sole='M_Cloth_White', nose=1.15),
    dict(LIMBS, name='L', skin='M_Skin_Fair', hair='M_Hair_Brown', eye='M_Hair_Brown', style='bowl', top='smock', cloth='M_Cloth_Navy', under='M_Cloth_White', legs='M_Cloth_Grey', shoe='M_Cloth_Black', sole='M_Cloth_White', glasses='M_Cloth_Red', face=0.98),
]


def child(who):
    body = Child('SM_Person_' + who['name'], HEIGHT, 22000)
    trunk(body, who)
    head(body, who)
    limbs = dict(who, top='sweater' if who['top'] == 'smock' else who['top'])  # the smock is gathered at the wrists
    return body, leg(limbs), arm(limbs), who


def turn(d):                               # degrees, positive forwards
    return Matrix.Rotation(math.radians(-d), 4, 'X')


def pose(one, at, walk=None, seat=None, yaw=0):
    """As `City/WalkingBody.cpp` does: walk, the angle of the cycle; seat, the height of a chair (m), arms on a table."""
    body, (thigh, shin), (up, low), _ = one
    k = HEIGHT / 1.75
    here = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
    hip = HIP[1] * k if seat is None else seat + SEAT / 100 * k
    lean = Matrix.Translation((0, 0, hip)) @ turn(0 if seat is None else 7) @ Matrix.Translation((0, 0, -HIP[1] * k))

    def put(asset, m, left=True):
        for ob in asset._objects(False):
            ob.matrix_world = here @ m @ (Matrix.Identity(4) if left else Matrix.Scale(-1, 4, (1, 0, 0)))
            bpy.context.scene.collection.objects.link(ob)
    put(body, lean)
    for s in (-1, 1):
        if seat is not None:
            fold = math.degrees(math.acos(min(max((hip - (HIP[1] - THIGH) * k) / (THIGH * k), -0.1), math.cos(math.radians(76)))))
            angles = fold, -fold, 20, 62
        elif walk is None:
            angles = 0, 0, 2, 10
        else:
            t = walk + (math.pi if s < 0 else 0)
            angles = 23 * math.sin(t), -3 - 40 * max(0, math.cos(t - 0.35)) ** 2, -19 * math.sin(t) + 2, 19 - 5.4 * math.sin(t)
        for base, (x, z), first, upper, drop, second, lower in ((Matrix.Translation((0, 0, hip - HIP[1] * k)), HIP, angles[0], thigh, THIGH, angles[1], shin), (lean, SHOULDER, angles[2], up, UPPER, angles[3], low)):
            m = base @ Matrix.Translation((s * x * k, 0, z * k)) @ turn(first)
            put(upper, m, s > 0)
            put(lower, m @ Matrix.Translation((0, 0, -drop * k)) @ turn(second), s > 0)


def classroom(x, y, seat):
    """A chair and a table for the picture only."""
    a = nt.Asset('Studio_School', 'People', 2000, collision=False)
    a.box((0.34, 0.34, 0.02), (0, 0.06, seat - 0.01), 'M_Cloth_Beige', bevel=0.005)
    a.box((0.34, 0.02, 0.18), (0, 0.24, seat + 0.26), 'M_Cloth_Beige', bevel=0.005)
    a.box((0.60, 0.46, 0.02), (0, -0.42, seat + 0.24), 'M_Cloth_Beige', bevel=0.005)
    for s in (-1, 1):
        for cy, top in ((-0.10, seat), (0.24, seat + 0.34)):
            a.cyl(0.010, top, (s * 0.15, cy, top / 2), 'M_Cloth_Grey', seg=8)
        for cy in (-0.62, -0.22):
            a.cyl(0.012, seat + 0.23, (s * 0.27, cy, (seat + 0.23) / 2), 'M_Cloth_Grey', seg=8)
    a.place((x, y, 0))


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    people.DRAFT = draft = 'draft' in args
    letters = [x for x in args if len(x) == 1] or [w['name'] for w in WHO]
    nt.reset()
    group = [child(w) for w in WHO if w['name'] in letters]
    parts = [p for g in group for p in (g[0], *g[1], *g[2])]
    if not draft:
        for p in parts:
            p.export()
    n, shots, quality = len(group), nt.ART / 'renders', 32
    if draft:
        shots, quality = Path(os.environ.get('NT_DRAFTS', bpy.app.tempdir)), 12
    shot = lambda name, size=(1600, 800): nt.render(shots / (name + '.jpg'), size, quality)  # noqa: E731
    wide = (n - 1) / 2
    for i, one in enumerate(group):
        pose(one, ((i - wide) * 0.62, 0, 0), None if i % 2 else 0.9 + i)
        pose(one, (40 + (i - wide) * 0.62, 0, 0), None, yaw=75)                  # from the side
        pose(one, (80 + (i - wide) * 0.72, 0, 0), seat=0.365)          # at school
        classroom(80 + (i - wide) * 0.72, 0, 0.365)
        one[0].place((120 + (i - wide) * 0.34, 0, 0))
    nt.studio((0, 0, 0.64), (-0.5, -4.6, 1.05), 60)
    if 'faces' not in args:
        shot('A6_Children')
        nt.camera((40, 0, 0.64), (39.7, -4.6, 1.05), 60)
        shot('A6_Children_Side')
        nt.camera((80, -0.2, 0.55), (77.8, -3.6, 1.35), 50)
        shot('A6_Children_School')
    nt.camera((120, 0, 1.13), (119.88, -2.4, 1.18), 62)
    shot('A6_Children_Faces', (1600, 700))
    if not draft:
        nt.save('Children')
        nt.write_qa('A6_Children', parts)


if __name__ == '__main__':
    main()
