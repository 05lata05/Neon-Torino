"""People (A6): eight invented persons, each made of a trunk with the head, thigh, shin with the shoe, upper arm, forearm with the hand.

    blender --background --python art/tools/build_people.py      (-- draft [letters]: small quick pictures, no export)

The code (`City/WalkingBody`) uses every limb twice, mirrored, and turns it at hip, knee, shoulder and elbow: walking
without a skeleton. Shapes come from `clay.py`: volumes melted into each other, then thinned. Invented: everything; no
real person is portrayed. Measures are for someone 1.75 m tall, then scaled: hips 0.90 m, knees 0.47, shoulders 1.40
(0.188 or, narrow persons, 0.166 m from the middle), elbow 0.29 below the shoulder.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402

import nt_art as nt  # noqa: E402
from clay import bone, both, carve, chain, column, ell, folds, grow, half, melt, mesh, mirror  # noqa: E402
from nt_art import Asset  # noqa: E402

HIP, SHOULDER = (0.095, 0.90), (0.188, 1.40)
NARROW = 0.166
THIGH, UPPER = 0.43, 0.29
DRAFT = False


class Body(Asset):
    def __init__(self, name, height, budget=6000):
        super().__init__(name, 'People', budget, collision=False)
        self.k = height / 1.75

    def _add(self, src, mat, matrix=None, **kw):
        s = Matrix.Scale(self.k, 4)
        return super()._add(src, mat, s if matrix is None else s @ matrix, **kw)

    def clay(self, shape, mat, low, high, step, triangles):
        return self._add(mesh(shape, low, high, step * (1.6 if DRAFT else 1), triangles), mat)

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


# ---- head: the chin at 1.515, the top of the skull at 1.745, the face towards -y ----

def skull(who):
    w = who.get('face', 1.0)               # width of jaw and cheeks
    old = who.get('old', 0.0)
    fem = who.get('fem', 0.0)
    nose = who.get('nose', 1.0)
    face = melt(
        0.030, ell((0, 0.014, 1.664), (0.074, 0.092, 0.081)), ell((0, -0.030, 1.602), (0.060 * w, 0.062, 0.084)),
        ell((0, -0.036, 1.552), (0.048 * w, 0.048, 0.036)), ell((0, -0.074, 1.531), (0.018 + 0.006 * (1 - fem), 0.017, 0.014)),
        mirror(ell((0.041 * w, -0.058, 1.600 + 0.004 * fem), (0.021, 0.022, 0.020))))
    face = melt(0.016, face, bone((-0.034, -0.076, 1.656), (0.034, -0.076, 1.656), 0.010 - 0.003 * fem, 0.010 - 0.003 * fem))
    face = carve(face, 0.014, mirror(ell((0.031, -0.105, 1.635), (0.018, 0.021, 0.0125))))
    lids = mirror(carve(ell((0.031, -0.0765, 1.6355), (0.0150, 0.0150, 0.0145)), 0.002, ell((0.0315, -0.094, 1.6343), (0.0132, 0.020, 0.0043 + 0.0006 * fem - 0.0008 * old))))
    face = melt(0.004, face, lids)
    face = melt(0.010, face, bone((0, -0.086, 1.648), (0, -0.108 - 0.004 * nose, 1.603), 0.0068, 0.0092 * nose), ell((0, -0.1115 - 0.003 * nose, 1.600), (0.0100 * nose, 0.0100, 0.0088)),
                mirror(ell((0.0115 * nose, -0.1025, 1.5965), (0.0070, 0.0095, 0.0066))))
    face = carve(face, 0.003, mirror(ell((0.0062, -0.1075, 1.5895), (0.0036, 0.0052, 0.0040))))
    face = melt(0.012, face, ell((0, -0.086, 1.566), (0.027, 0.012, 0.016)))     # mouth
    face = carve(face, 0.004, bone((-0.021, -0.1015, 1.5655), (0.021, -0.1015, 1.5655), 0.0018, 0.0018), bone((0, -0.1045, 1.586), (0, -0.102, 1.577), 0.002, 0.002))
    if old:
        face = carve(face, 0.006, mirror(bone((0.019, -0.103, 1.596), (0.031, -0.090, 1.566), 0.0022, 0.0018)), mirror(bone((0.022, -0.0985, 1.619), (0.040, -0.088, 1.613), 0.0020, 0.0015)))
    ear = carve(ell((0.0775, 0.010, 1.620), (0.0095, 0.017, 0.028)), 0.005, ell((0.0865, 0.005, 1.623), (0.0062, 0.0100, 0.018)))
    neck = melt(0.02, bone((0, 0.010, 1.42), (0, 0.004, 1.56), 0.056 - 0.009 * fem, 0.050 - 0.009 * fem), ell((0, -0.043, 1.505), (0.012, 0.012, 0.014 * (1 - fem) + 0.004)))
    return melt(0.022, melt(0.006, face, mirror(ear)), neck)


def front(shape):
    """The drawing of a shape carried through the depth of the face."""
    return lambda p: shape(p * (1, 0, 1))


def head(a, who):
    skin, hair = who['skin'], who['hair']
    s = skull(who)
    a.clay(s, skin, (-0.10, -0.135, 1.45), (0.10, 0.12, 1.76), 0.0030, 4200)
    full = 0.0030 + 0.0010 * who.get('fem', 0) + (0.0008 if skin == 'M_Skin_Dark' else 0)
    lips = melt(0.0015, front(chain([(-0.022, 0, 1.5655), (-0.010, 0, 1.5688), (-0.004, 0, 1.5704), (0, 0, 1.5694), (0.004, 0, 1.5704), (0.010, 0, 1.5688), (0.022, 0, 1.5655)],
                                    [0.0008, full * 0.75, full * 0.95, full * 0.8, full * 0.95, full * 0.75, 0.0008], k=0.001)),
                front(chain([(-0.021, 0, 1.5650), (-0.009, 0, 1.5618), (0.009, 0, 1.5618), (0.021, 0, 1.5650)], [0.0008, full, full, 0.0008], k=0.001)))
    a.clay(both(lips, grow(s, 0.0013), 0.001), 'M_Lips', (-0.026, -0.112, 1.552), (0.026, -0.070, 1.580), 0.0011, 400)
    for side in (-1, 1):
        a.clay(ell((side * 0.031, -0.0765, 1.6355), (0.0126,) * 3), 'M_Eye_White', (side * 0.031 - 0.014, -0.0905, 1.6215), (side * 0.031 + 0.014, -0.0625, 1.6495), 0.0028, 160)
        a.clay(ell((side * 0.0306, -0.0846, 1.6350), (0.0066, 0.0051, 0.0066)), 'M_Rubber_Black' if hair != 'M_Hair_Blond' else 'M_Denim', (side * 0.031 - 0.008, -0.0915, 1.6275),
               (side * 0.031 + 0.008, -0.078, 1.6430), 0.0014, 90)
    fem = who.get('fem', 0)
    brow = mirror(front(chain([(0.013, 0, 1.6535), (0.030, 0, 1.6590), (0.047, 0, 1.6535)], [0.0040 - 0.0012 * fem, 0.0036 - 0.0012 * fem, 0.0012])))
    a.clay(both(brow, grow(s, 0.0014), 0.001), hair, (-0.055, -0.115, 1.645), (0.055, -0.045, 1.67), 0.0014, 420)
    hairdo(a, who, s)


def strands(shape, deep=0.0010, n=38):
    def f(p):
        t = np.arctan2(p[:, 0], p[:, 1] - 0.01)
        return shape(p) - deep * np.sin(t * n + 9 * np.sin(p[:, 2] * 19)) - deep * np.sin(t * n * 0.37 + p[:, 2] * 40)
    return f


def hairdo(a, who, s):
    style, hair = who['style'], who['hair']
    top = 0.006 if style in ('short', 'hat', 'cap') else 0.011
    cap = melt(0.02, ell((0, 0.016, 1.666), (0.074 + top, 0.092 + top, 0.081 + top * 1.3)), ell((0, 0.035, 1.600), (0.064 + top, 0.064 + top, 0.070)))
    face = melt(0.02, ell((0, -0.105, 1.618), (0.071, 0.088, 0.078)), ell((0, -0.06, 1.52), (0.085, 0.080, 0.075)))
    cap = carve(cap, 0.006, face, both(mirror(ell((0.085, -0.004, 1.600), (0.030, 0.027, 0.046))), half(2, 1.40, 1)))
    low = 1.545
    if style == 'long':
        fall = mirror(chain([(0.060, 0.022, 1.690), (0.080, 0.020, 1.590), (0.088, 0.024, 1.480), (0.080, 0.020, 1.390)], [0.026, 0.026, 0.028, 0.014], flat=(1, 1.7, 1)))
        back = melt(0.03, ell((0, 0.060, 1.58), (0.080, 0.050, 0.12)), ell((0, 0.082, 1.46), (0.098, 0.036, 0.105)))
        cap = melt(0.02, cap, carve(melt(0.03, fall, back), 0.01, ell((0, -0.10, 1.59), (0.075, 0.10, 0.12))))
        low = 1.34
    elif style == 'bun':
        cap = melt(0.008, cap, ell((0, 0.108, 1.700), (0.038, 0.034, 0.036)))
    elif style == 'curly':
        base = melt(0.03, cap, carve(ell((0, 0.030, 1.665), (0.112, 0.110, 0.108)), 0.012, ell((0, -0.115, 1.60), (0.076, 0.094, 0.092))))

        def cap(p, base=base):
            return base(p) - 0.0055 * np.sin(p[:, 0] * 260) * np.sin(p[:, 1] * 240 + 1) * np.sin(p[:, 2] * 250)
    a.clay(cap if style == 'curly' else strands(cap), hair, (-0.13, -0.11, low), (0.13, 0.155, 1.79), 0.0034, 4600)
    if who.get('beard'):
        jaw = both(both(grow(s, 0.0065), half(2, 1.592, -1), 0.012), half(1, 0.004, -1), 0.012)
        jaw = carve(both(jaw, half(2, 1.505, 1), 0.01), 0.004, ell((0, -0.105, 1.5655), (0.026, 0.03, 0.0085)), ell((0, -0.10, 1.606), (0.034, 0.05, 0.022)))
        a.clay(strands(jaw, 0.0008, 90), hair, (-0.08, -0.12, 1.50), (0.08, 0.02, 1.60), 0.0030, 1500)
    if who.get('glasses'):
        for side in (-1, 1):
            ring = [(side * 0.031 + 0.021 * math.cos(t), -0.1035 - 0.004 * abs(math.sin(t)), 1.634 + 0.016 * math.sin(t)) for t in [2 * math.pi * i / 14 for i in range(14)]]
            a.tube(ring, 0.0016, 'M_Metal_Black', seg=5, closed=True)
            a.tube([(side * 0.052, -0.102, 1.638), (side * 0.076, -0.070, 1.640), (side * 0.083, 0.012, 1.638), (side * 0.080, 0.030, 1.620)], 0.0015, 'M_Metal_Black', seg=5)
        a.tube([(-0.010, -0.106, 1.638), (0, -0.109, 1.641), (0.010, -0.106, 1.638)], 0.0015, 'M_Metal_Black', seg=5)
    if style == 'hat':                     # a felt hat
        a.loft([(0, 0.006, 0.118, 0.142, 1.700), (0, 0.006, 0.130, 0.156, 1.703), (0, 0.006, 0.130, 0.156, 1.707), (0, 0.006, 0.100, 0.122, 1.712)], who['hat'], seg=28, power=2.0)
        crown = carve(column([(0, 0.008, 0.090, 0.110, 1.700), (0, 0.008, 0.087, 0.107, 1.76), (0, 0.008, 0.072, 0.092, 1.806)], 2.1), 0.02, ell((0, 0.01, 1.825), (0.022, 0.075, 0.022)))
        a.clay(crown, who['hat'], (-0.10, -0.12, 1.69), (0.10, 0.13, 1.82), 0.005, 1100)
        a.loft([(0, 0.008, 0.0925, 0.1125, 1.710), (0, 0.008, 0.0915, 0.1115, 1.728)], 'M_Cloth_Black', seg=28, power=2.0, cap=False)
    if style == 'cap':
        dome = both(ell((0, 0.012, 1.675), (0.087, 0.107, 0.091)), half(2, 1.688, 1), 0.004)
        peak = both(ell((0, -0.105, 1.690), (0.070, 0.082, 0.016)), half(2, 1.690, 1), 0.003)
        a.clay(melt(0.008, dome, carve(peak, 0.004, ell((0, -0.10, 1.683), (0.08, 0.092, 0.014)))), who['hat'], (-0.10, -0.20, 1.68), (0.10, 0.13, 1.775), 0.0036, 1500)


# ---- trunk ----

def trunk(a, who):
    fem, belly, old = who.get('fem', 0.0), who.get('belly', 0.0), who.get('old', 0.0)
    side = NARROW if who.get('narrow') else SHOULDER[0]
    w = side / SHOULDER[0]
    pelvis = melt(0.03, column([(0, 0.008, 0.140, 0.095, 0.80), (0, 0.010, 0.166 + 0.008 * fem, 0.112, 0.89), (0, 0.004, 0.158, 0.106, 0.98), (0, 0.0, 0.140 - 0.012 * fem, 0.096, 1.06)], 2.3),
                  mirror(ell((0.068, 0.060, 0.905), (0.078, 0.066 + 0.006 * fem, 0.080))))
    pelvis = carve(pelvis, 0.03, ell((0, 0.0, 0.780), (0.012, 0.16, 0.035)))
    a.clay(folds(pelvis, 0.0025, seed=3), who['legs'], (-0.20, -0.15, 0.79), (0.20, 0.17, 1.06), 0.0065, 1500)
    b = belly
    torso = column([(0, 0.006, 0.166 + 0.008 * fem + b * 0.3, 0.116 + b * 0.6, 0.93), (0, 0.0, 0.156 - 0.014 * fem + b * 0.4, 0.106 + b, 1.03), (0, 0.0, 0.152 - 0.020 * fem + b * 0.3, 0.102 + b * 0.8, 1.12),
                    (0, 0.0, 0.160 * w, 0.112 + b * 0.3, 1.24), (0, 0.004, 0.166 * w, 0.112, 1.33), (0, 0.010, 0.140 * w, 0.092, 1.405), (0, 0.012, 0.085, 0.066, 1.462)], 2.3)
    chest = mirror(ell((0.070, -0.066 - 0.012 * fem, 1.285 - 0.012 * fem), (0.075 - 0.012 * fem, 0.050 + 0.012 * fem, 0.060 - 0.004 * fem)))
    yoke = mirror(bone((0.045, 0.012, 1.440), (side - 0.014, 0.006, 1.388), 0.044, 0.043))
    back = mirror(ell((0.075, 0.070, 1.31), (0.075, 0.045, 0.095)))
    torso = melt(0.035, torso, chest, yoke, back)
    if old:
        torso = melt(0.05, torso, ell((0, 0.085, 1.38), (0.12, 0.050, 0.10)))
    kind, cloth = who['top'], who['cloth']
    thick = {'coat': 0.016, 'jacket': 0.012, 'hoodie': 0.011, 'sweater': 0.008, 'shirt': 0.005}[kind]
    waist = lambda p: np.exp(-((p[:, 2] - 1.03) / 0.10) ** 2) * 0.8 + 0.25  # noqa: E731
    shell = grow(torso, thick)
    hem = 0.93
    if kind == 'coat':
        hem = 0.66
        shell = melt(0.03, shell, column([(0, 0.008, 0.212, 0.192 + b, 0.60), (0, 0.008, 0.194, 0.162 + b, 0.80), (0, 0.004, 0.172 + b * 0.3, 0.124 + b, 1.02), (0, 0.0, 0.150, 0.105 + b, 1.10)], 2.4))
    elif kind in ('jacket', 'hoodie'):
        shell = melt(0.02, shell, column([(0, 0.006, 0.182 + b * 0.3, 0.130 + b * 0.8, 0.84), (0, 0.004, 0.176 + b * 0.3, 0.126 + b * 0.9, 0.96), (0, 0.0, 0.158 + b * 0.3, 0.112 + b * 0.8, 1.08)], 2.4))
        hem = 0.86 if kind == 'jacket' else 0.90
    else:
        shell = melt(0.02, shell, column([(0, 0.006, 0.174 + b * 0.3, 0.124 + b * 0.7, 0.86), (0, 0.004, 0.170 + b * 0.3, 0.120 + b * 0.8, 0.96), (0, 0.0, 0.150 + b * 0.3, 0.106 + b * 0.8, 1.06)], 2.3))
    collar = 0.062 if kind in ('coat', 'jacket') else 0.054
    shell = carve(shell, 0.006, bone((0, -0.004, 1.40), (0, -0.016, 1.60), collar - 0.006 * fem, collar + 0.02))
    opening = None
    if kind in ('coat', 'jacket'):         # open at the neck, a line down the front
        shell = carve(shell, 0.006, chain([(0, -0.125, 1.33), (0, -0.075, 1.47)], [0.010, 0.050]))
        opening = [(0, -0.20, z) for z in (hem - 0.05, 1.33)]
        shell = carve(shell, 0.004, lambda p: np.maximum(np.abs(p[:, 0] - 0.012) - 0.0015, both(grow(torso, thick - 0.004), half(1, 0.0, -1))(p) * -1))
    a.clay(both(folds(shell, 0.004 if kind != 'shirt' else 0.0035, waist, seed=len(who['name']) + ord(who['name'][-1])), half(2, hem, 1), 0.006), cloth, (-0.27, -0.23, hem - 0.01), (0.27, 0.21, 1.53), 0.0055, 5200)
    neck = bone((0, 0.010, 1.42), (0, 0.004, 1.52), 0.060 - 0.008 * fem, 0.056 - 0.008 * fem)
    # what shows at the neck: a shirt under the coat, else the inside of the collar
    inner = both(melt(0.02, grow(torso, 0.004 if kind in ('coat', 'jacket') else 0.001), grow(neck, 0.004)), half(2, 1.18 if kind in ('coat', 'jacket') else 1.38, 1))
    a.clay(both(both(inner, half(2, 1.470, -1)), half(1, 0.075, -1)), who.get('under', cloth), (-0.12, -0.15, 1.17), (0.12, 0.09, 1.48), 0.006, 800)
    if kind in ('coat', 'jacket'):
        flap = mirror(chain([(0.070, 0.045, 1.475), (0.074, -0.030, 1.462), (0.052, -0.098, 1.400), (0.016, -0.128, 1.315)], [0.014, 0.016, 0.020, 0.006], flat=(1, 0.55, 1)))
        a.clay(melt(0.01, flap, bone((-0.055, 0.066, 1.478), (0.055, 0.066, 1.478), 0.015, 0.015)), cloth, (-0.11, -0.16, 1.29), (0.11, 0.10, 1.51), 0.0045, 1500)
        for z in ((1.24, 1.12, 1.0, 0.88) if kind == 'coat' else (1.22, 1.12, 1.02)):
            front = next(y for y in np.arange(-0.24, 0, 0.001) if shell(np.array([[-0.014, y, z]]))[0] < 0)
            a.cyl(0.0085, 0.005, (-0.014, front - 0.001, z), 'M_Metal_Black', axis='y', seg=10)
        assert opening
    elif kind == 'shirt':
        flap = mirror(chain([(0.045, 0.045, 1.478), (0.058, -0.010, 1.472), (0.040, -0.060, 1.448), (0.022, -0.082, 1.410)], [0.007, 0.009, 0.010, 0.004], flat=(1, 0.6, 1.3)))
        a.clay(melt(0.006, flap, bone((-0.04, 0.056, 1.480), (0.04, 0.056, 1.480), 0.010, 0.010)), cloth, (-0.08, -0.10, 1.39), (0.08, 0.08, 1.50), 0.004, 900)
    elif kind == 'sweater':
        ring = [((0.061 - 0.007 * fem) * math.cos(t), 0.004 + (0.063 - 0.007 * fem) * math.sin(t), 1.480 + 0.013 * math.sin(t)) for t in [2 * math.pi * i / 22 for i in range(22)]]
        a.tube(ring, 0.0105, cloth, seg=8, closed=True)
        a.loft([(0, 0.006, 0.176 + b * 0.3, 0.126 + b * 0.75, 0.922), (0, 0.006, 0.179 + b * 0.3, 0.129 + b * 0.75, 0.945), (0, 0.006, 0.174 + b * 0.3, 0.124 + b * 0.75, 0.968)], cloth, seg=30, cap=False)
    elif kind == 'hoodie':                 # the hood lies on the back
        hood = carve(melt(0.03, mirror(chain([(0.035, -0.072, 1.432), (0.074, -0.010, 1.468), (0.060, 0.085, 1.462)], [0.018, 0.026, 0.034])), ell((0, 0.105, 1.430), (0.088, 0.046, 0.062))), 0.012,
                     ell((0, 0.055, 1.515), (0.052, 0.062, 0.050)))
        a.clay(folds(hood, 0.002, seed=9), cloth, (-0.12, -0.11, 1.35), (0.12, 0.17, 1.52), 0.005, 1500)
        a.box((0.21, 0.012, 0.12), (0, -0.140 - b, 1.02), cloth, bevel=0.005, seg=2)
        for s in (-1, 1):
            a.tube([(s * 0.026, -0.095, 1.425), (s * 0.030, -0.134, 1.36), (s * 0.028, -0.139, 1.27)], 0.0028, 'M_Cloth_White', seg=5)


# ---- limbs, hanging from their joint; the model is the left one (+x) ----

def leg(who):
    n, h = who['name'], who['height']
    wide = who.get('wide', 1.0)
    fem = who.get('fem', 0.0)
    drop, long = who.get('thigh', THIGH), who.get('foot', 1.0)  # children (build_children.py) have their own
    a = Body('SM_Person_{}_Leg'.format(n), h, 1800)
    thigh = melt(0.03, bone((-0.004, 0.0, 0.0), (0.0, -0.002, -drop), 0.087 * wide, 0.059 * wide, (1, 1.06, 1)), ell((0.0, -0.022, -0.18), (0.066 * wide, 0.066 * wide, 0.17)),
                 ell((0.0, 0.026, -0.05), (0.070 * wide, 0.066 * wide, 0.09)))
    crease = lambda p: 0.3 + np.exp(-((p[:, 2] + drop) / 0.07) ** 2) + 0.7 * np.exp(-((p[:, 2] + 0.05) / 0.06) ** 2)  # noqa: E731
    a.clay(folds(thigh, 0.0032, crease, seed=5), who['legs'], (-0.12, -0.12, -0.51), (0.12, 0.13, 0.10), 0.006, 1500)
    b = Body('SM_Person_{}_Shin'.format(n), h, 4200)
    z = drop - who.get('hip', HIP[1])  # the ground
    cuff = who.get('cuff', 0.055)
    shin = melt(0.03, bone((0, -0.002, 0), (0, 0.010, z + 0.095), 0.057 * wide, cuff), ell((0, 0.022, -0.13), (0.054 * wide, 0.052 * wide, 0.11)))
    crease = lambda p: 0.25 + np.exp(-(p[:, 2] / 0.06) ** 2) + 1.3 * np.exp(-((p[:, 2] - z - 0.12) / 0.05) ** 2)  # noqa: E731
    b.clay(both(folds(shin, 0.0035, crease, seed=8), half(2, z + 0.062, 1), 0.004), who['legs'], (-0.10, -0.10, z + 0.055), (0.10, 0.12, 0.07), 0.0055, 1500)
    foot = melt(0.02, bone((0, 0.022, z + 0.050), (0.006, -0.110, z + 0.030), 0.040, 0.034, (1, 1, 0.9)), ell((0.004, -0.060, z + 0.036), (0.047, 0.115, 0.036)),
                bone((0, 0.016, z + 0.06), (0, 0.022, z + 0.115), 0.040, 0.040 - 0.006 * fem), ell((0.006, -0.128, z + 0.030), (0.041, 0.046, 0.030)))
    if long != 1:
        foot = (lambda p, short=foot: short(p * (1, 1 / long, 1)))
    shoe = both(foot, half(2, z + 0.020, 1), 0.004)
    b.clay(shoe, who['shoe'], (-0.07, -0.20 * long, z + 0.015), (0.07, 0.09 * long, z + 0.125), 0.0042, 1300)
    outline = both(grow(both(foot, half(2, z + 0.012, 1), 0.002), 0.0045), both(half(2, z + 0.002, 1), half(2, z + (0.034 if who['sole'] == 'M_Cloth_White' else 0.024), -1)), 0.004)
    b.clay(outline, who['sole'], (-0.07, -0.21 * long, z - 0.002), (0.07, 0.09 * long, z + 0.04), 0.0045, 600)
    if who['sole'] == 'M_Cloth_White':     # laces
        for i in range(4):
            y, up = (-0.075 + 0.018 * i) * long, 0.066 + 0.0085 * i
            b.tube([(-0.022, y + 0.004, z + up - 0.004), (0.002, y - 0.004, z + up + 0.0035), (0.026, y + 0.004, z + up - 0.004)], 0.0026, 'M_Cloth_White', seg=5)
    return a, b


def arm(who):
    n, h = who['name'], who['height']
    slim = 1 - 0.12 * who.get('fem', 0.0)
    upper = who.get('upper', UPPER)
    thick = {'coat': 0.013, 'jacket': 0.010, 'hoodie': 0.010, 'sweater': 0.006, 'shirt': 0.004}[who['top']]
    a = Body('SM_Person_{}_Arm'.format(n), h, 1800)
    up = melt(0.02, bone((-0.004, 0.004, -0.004), (0.004, 0.006, -upper), 0.043 * slim + thick * 0.5, 0.036 * slim + thick, (1, 1.05, 1)), ell((0.004, 0.0, -0.055), (0.043 * slim, 0.050 * slim, 0.066)))
    crease = lambda p: 0.25 + 1.1 * np.exp(-((p[:, 2] + upper) / 0.06) ** 2)  # noqa: E731
    a.clay(folds(up, 0.0034, crease, seed=11, scale=(10, 10, 46)), who['cloth'], (-0.09, -0.09, -0.36), (0.10, 0.10, 0.07), 0.0055, 1500)
    b = Body('SM_Person_{}_Forearm'.format(n), h, 5200)
    end = -who.get('fore', 0.250)
    low = bone((0.004, 0.006, 0), (0.002, 0.0, end), 0.036 * slim + thick, 0.026 * slim + thick, (1, 1.1, 1))
    crease = lambda p: 0.2 + np.exp(-(p[:, 2] / 0.05) ** 2) + 0.7 * np.exp(-((p[:, 2] - end) / 0.05) ** 2)  # noqa: E731
    b.clay(both(folds(low, 0.0032, crease, seed=13, scale=(10, 10, 46)), half(2, end + 0.004, 1), 0.004), who['cloth'], (-0.08, -0.08, end - 0.002), (0.08, 0.09, 0.06), 0.005, 1400)
    if who['top'] in ('sweater', 'hoodie'):
        r = 0.028 * slim + thick
        b.loft([(0.002, 0, r - 0.004, r - 0.002, end - 0.012), (0.002, 0, r, r + 0.003, end - 0.006), (0.002, 0, r + 0.001, r + 0.004, end + 0.030), (0.002, 0, r - 0.002, r, end + 0.040)], who['cloth'], seg=16, power=2.0)
    # hand: the back outwards (+x), the thumb forwards (-y), fingers half closed
    g = slim
    palm = melt(0.016, bone((0.001, 0.0, end + 0.02), (0.0, 0.0, end - 0.030), 0.021 * g, 0.022 * g, (0.85, 1.15, 1)), ell((-0.002, -0.002, end - 0.066), (0.0155 * g, 0.040 * g, 0.044 * g)),
                ell((-0.008, -0.024, end - 0.050), (0.015 * g, 0.017 * g, 0.028 * g)))
    fingers = []
    for i, (y, long) in enumerate(((-0.030, 0.94), (-0.0105, 1.04), (0.0095, 1.0), (0.0275, 0.82))):
        top = end - 0.098 * g + 0.004 * abs(i - 1.3)
        r = 0.0088 * g if i < 3 else 0.0076 * g
        fingers.append(chain([(0.001, y * g, top), (-0.004, y * 1.04 * g, top - 0.036 * long * g), (-0.017, y * 1.03 * g, top - 0.057 * long * g), (-0.031, y * g, top - 0.066 * long * g)], [r, r * 0.96, r * 0.90, r * 0.78]))
    thumb = chain([(-0.008, -0.026 * g, end - 0.034), (-0.017, -0.045 * g, end - 0.062), (-0.024, -0.050 * g, end - 0.086), (-0.029, -0.048 * g, end - 0.106)], [0.0125 * g, 0.0105 * g, 0.0095 * g, 0.0075 * g])

    def hand(p, parts=fingers):            # fingers melt with the palm, not with each other
        d = np.min([f(p) for f in parts], axis=0)
        return melt(0.009, palm, lambda q: d, thumb)(p)
    b.clay(hand, who['skin'], (-0.055, -0.075, end - 0.185), (0.040, 0.060, end + 0.022), 0.0026, 2600)
    return a, b


# ---- the eight ----

WHO = [
    dict(name='A', height=1.78, skin='M_Skin', hair='M_Hair_Dark', style='short', top='coat', cloth='M_Cloth_Navy', under='M_Cloth_White', legs='M_Cloth_Grey', shoe='M_Leather_Brown', sole='M_Rubber_Black',
         beard=True, nose=1.05),
    dict(name='B', height=1.68, skin='M_Skin_Fair', hair='M_Hair_Brown', style='long', top='jacket', cloth='M_Cloth_Beige', under='M_Cloth_White', legs='M_Denim', shoe='M_Leather_Brown', sole='M_Rubber_Black',
         fem=1.0, narrow=True, wide=0.90, cuff=0.044, face=0.93, nose=0.85),
    dict(name='C', height=1.75, skin='M_Skin', hair='M_Hair_Brown', style='short', top='sweater', cloth='M_Cloth_Green', legs='M_Denim', shoe='M_Cloth_Black', sole='M_Cloth_White'),
    dict(name='D', height=1.66, skin='M_Skin_Fair', hair='M_Hair_Grey', style='hat', hat='M_Cloth_Green', top='jacket', cloth='M_Cloth_Grey', under='M_Cloth_Sky', legs='M_Cloth_Beige', shoe='M_Leather_Brown',
         sole='M_Rubber_Black', old=1.0, belly=0.030, glasses=True, nose=1.2, wide=1.03),
    dict(name='E', height=1.70, skin='M_Skin_Dark', hair='M_Hair_Dark', style='curly', top='sweater', cloth='M_Cloth_Red', legs='M_Cloth_Black', shoe='M_Cloth_White', sole='M_Cloth_White', fem=1.0, narrow=True,
         wide=0.88, cuff=0.040, face=0.95, nose=1.0),
    dict(name='F', height=1.82, skin='M_Skin', hair='M_Hair_Dark', style='short', top='shirt', cloth='M_Cloth_Sky', under='M_Cloth_White', legs='M_Cloth_Beige', shoe='M_Cloth_White', sole='M_Cloth_White', glasses=True, face=1.04, belly=0.008),
    dict(name='G', height=1.61, skin='M_Skin_Fair', hair='M_Hair_Grey', style='bun', top='coat', cloth='M_Cloth_Wine', under='M_Cloth_Black', legs='M_Cloth_Black', shoe='M_Cloth_Black', sole='M_Rubber_Black', fem=1.0,
         old=1.0, narrow=True, belly=0.018, wide=0.95, cuff=0.046),
    dict(name='H', height=1.73, skin='M_Skin_Dark', hair='M_Hair_Dark', style='cap', hat='M_Cloth_Black', top='hoodie', cloth='M_Cloth_Grey', legs='M_Cloth_Black', shoe='M_Cloth_Red', sole='M_Cloth_White', cuff=0.046),
]


def person(who):
    h = who['height']
    body = Body('SM_Person_' + who['name'], h, 22000)
    trunk(body, who)
    head(body, who)
    n = who['name']
    if n == 'A':                           # scarf
        ring = [(0.078 * math.cos(t), 0.002 + 0.080 * math.sin(t), 1.478 + 0.012 * math.sin(t)) for t in [2 * math.pi * i / 20 for i in range(20)]]
        body.tube(ring, 0.021, 'M_Cloth_Wine', seg=9, closed=True)
        body.box((0.070, 0.020, 0.24), (0.040, -0.137, 1.345), 'M_Cloth_Wine', bevel=0.008, seg=2, rot=(-7, 0, 0))
    if n == 'B':                           # shoulder bag
        body.box((0.085, 0.27, 0.20), (0.262, 0.03, 0.90), 'M_Leather_Brown', bevel=0.022, seg=3)
        body.tube([(0.235, -0.08, 0.99), (0.205, -0.07, 1.22), (0.150, -0.010, 1.472), (0.165, 0.060, 1.40), (0.225, 0.13, 0.99)], 0.007, 'M_Leather_Brown', seg=6)
    if n == 'C':                           # backpack
        body.clay(folds(melt(0.03, column([(0, 0.205, 0.142, 0.070, 0.97), (0, 0.210, 0.150, 0.082, 1.08), (0, 0.205, 0.146, 0.076, 1.28), (0, 0.190, 0.105, 0.050, 1.42)], 3.2), ell((0, 0.275, 1.07), (0.105, 0.040, 0.085))), 0.003, seed=4),
                  'M_Cloth_Grey', (-0.17, 0.10, 0.95), (0.17, 0.33, 1.45), 0.0065, 1700)
        for s in (-1, 1):
            body.tube([(s * 0.085, 0.150, 1.385), (s * 0.098, 0.070, 1.478), (s * 0.108, -0.020, 1.472), (s * 0.118, -0.108, 1.375), (s * 0.130, -0.122, 1.22), (s * 0.158, -0.030, 1.07), (s * 0.140, 0.150, 1.02)],
                      0.0125, 'M_Cloth_Grey', seg=7)
    if n == 'H':                           # headphones round the neck
        body.tube([(0.082 * math.cos(t), -0.004 + 0.080 * math.sin(t), 1.492 + 0.012 * math.sin(t)) for t in [math.radians(-50 + 28 * i) for i in range(11)]], 0.0075, 'M_Cloth_Black', seg=7)
        for s in (-1, 1):
            body.cyl(0.030, 0.030, (s * 0.056, -0.072, 1.476), 'M_Cloth_Black', axis='x', seg=16)
    return body, leg(who), arm(who), who


def pose(one, at, walk=0.0, run=False):
    """Places a person as the code does (`City/WalkingBody.cpp`): walk is the angle of the cycle, None standing."""
    body, (thigh, shin), (up, low), who = one
    k = who['height'] / 1.75
    side = NARROW if who.get('narrow') else SHOULDER[0]
    body.place(at)
    rot = lambda d: Matrix.Rotation(math.radians(-d), 4, 'X')  # noqa: E731  positive: forwards
    for s in (-1, 1):
        t = 0 if walk is None else walk + (math.pi if s < 0 else 0)
        size = 0 if walk is None else (1.55 if run else 1)
        hip, knee = 23 * size * math.sin(t), -(4 + (52 if run else 40) * size * max(0, math.cos(t - 0.35)) ** 2)
        sh, elbow = -20 * size * math.sin(t), (10 if walk is None else 85 if run else 20)
        for (x, z), a1, part, joint, a2, end in (((HIP[0], HIP[1]), hip, thigh, THIGH, knee, shin), ((side, SHOULDER[1]), sh, up, UPPER, elbow, low)):
            top = Matrix.Translation((at[0] + s * x * k, at[1], at[2] + z * k)) @ rot(a1)
            for asset, m in ((part, top), (end, top @ Matrix.Translation((0, 0, -joint * k)) @ rot(a2))):
                for ob in asset._objects(False):
                    ob.matrix_world = m @ (Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else Matrix.Identity(4))
                    bpy.context.scene.collection.objects.link(ob)


def main():
    global DRAFT
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    DRAFT = 'draft' in args
    letters = [x for x in args if len(x) == 1] or [w['name'] for w in WHO]
    nt.reset()
    group = [person(w) for w in WHO if w['name'] in letters]
    parts = [p for g in group for p in (g[0], *g[1], *g[2])]
    if not DRAFT:
        for p in parts:
            p.export()
    n = len(group)
    for i, one in enumerate(group):
        pose(one, ((i - (n - 1) / 2) * 0.82, 0.12 * (i % 2), 0), None if i % 3 == 2 else 0.9 + i)
    nt.studio((0, 0, 0.93), (-0.12 * n, -1.05 * n - 1.1, 1.45), 45)
    nt.render(nt.ART / 'renders' / 'A6_People.jpg', (1600, 800), 16 if DRAFT else 32)
    cam = bpy.context.scene.camera
    for name, x, z, back in [('A6_Faces', 0, 1.60, 0.95)]:
        for i, one in enumerate(group):    # heads in a row, brought together
            extra = bpy.data.collections.new('Head')
            bpy.context.scene.collection.children.link(extra)
            one[0].place(((i - (n - 1) / 2) * 0.36, -6, (1.75 - one[3]['height']) * 0.92), extra)
        cam.location = (-0.25 * n / 4, -6 - 0.50 * n - 0.25, 1.66)
        target = Matrix.Translation((0, -6, 1.585)).translation
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        nt.render(nt.ART / 'renders' / (name + '.jpg'), (1600, 700), 16 if DRAFT else 32)
    if not DRAFT:
        nt.save('People')
        nt.write_qa('A6_People', parts)


if __name__ == '__main__':
    main()
