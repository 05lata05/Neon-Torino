"""Giardino Tina Anselmi, between via San Marino and via Buenos Aires (A7).

    blender --background --python art/tools/build_tina_anselmi.py      (or plain Python with bpy)
    python tools/street_scene.py --layout                               (afterwards: puts its trees and benches in the game)

Real data, OpenStreetMap (metres [east, south] from the export's origin): the outline of the garden (way 787876930), the
paths and their paving, the basketball court (way 253390290: concrete, lit, fence 4 m high), the toret (placed by tools/street_scene.py).
From the aerial photo of Regione Piemonte (2010, looked at, not copied): where each plane tree stands (about 1 m of
error), the width of the two long paths, the clearing between the court and the building, the hedge south of the court.
From the press photos of the garden (August 2022, list in art/refs/README.md): plane trees, interlocking paving with a
low concrete kerb, bare earth with leaves, benches and dome bins, the shape of the marble plate and its words, the bushes
at the end of the path. The plate is clean here: the photos show it defaced.
Invented details: width of the short paths; the lines, hoops, gates and floodlights of the court; the play equipment and
its place (OSM has a playground, but its point falls on the court: it is in the clearing instead); the exact place of the
plate, benches, bins and lamps; heights and thicknesses. The conifers of the photo are not
placed. The building in the middle (OSM way 787876936) has burnt down: bare earth, and nothing stands on its place.

The model lies along the court's long side: Blender +X = `ALONG`, front (-Y) towards corso Cosenza. The trees, benches,
bins, lamps and hedges are not in the mesh: this script writes them in art/placements.json (`props`).
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

NAME = 'SM_Giardino_Tina_Anselmi'
PARK = [(-850, 704.7), (-832.3, 713.5), (-758.5, 750.1), (-755.5, 751.7), (-767.2, 774.3), (-768.9, 777.4), (-778.8, 796.5),
        (-782.6, 803.9), (-870.4, 758), (-883.8, 746.2)]
COURT = [(-858.9, 718.3), (-831.6, 734.5), (-842.9, 751), (-869.9, 735.2)]
BUILDING = [  # burnt down, see above
    (-821.4, 733.9), (-811.3, 739.8), (-815.8, 747.4), (-825.8, 741.4)]
# (width, points)
PATHS = [
    (4.0, [(-778.8, 796.5), (-823.6, 772.8), (-844.5, 761.7), (-878, 743.7)]),
    (3.0, [(-878, 743.7), (-859.9, 716.2), (-851.1, 709.5), (-834.4, 717.8)]),
    (4.0, [(-834.4, 717.8), (-820.6, 724.7), (-800.3, 734.9)]),
    (3.0, [(-800.3, 734.9), (-767.2, 774.3), (-768.9, 777.4), (-823.6, 772.8)]),
    (3.0, [(-834.4, 717.8), (-831.4, 711.4)]),
    (3.0, [(-800.3, 734.9), (-823.6, 772.8)]),
    (2.5, [(-820.6, 724.7), (-844.5, 761.7)]),
]
# trunks read on the aerial photo, in tenths of a metre from (-890, 693), row by row from the north
TREES = [
    (500, 195), (580, 230), (665, 268), (747, 312), (827, 352), (908, 390), (985, 425), (1075, 465), (1162, 505), (1247, 547), (1335, 592),
    (540, 320), (612, 352), (697, 392), (772, 437), (860, 475), (940, 515), (1020, 528), (1310, 670),
    (615, 440), (800, 555), (880, 585), (970, 600), (1050, 612),
    (565, 525), (680, 555), (747, 625), (840, 650), (910, 665), (1015, 695), (1105, 715), (1265, 755),
    (525, 590), (620, 635), (712, 680), (790, 735), (895, 725), (965, 780), (1050, 795), (1145, 810), (1222, 830),
    (195, 515), (275, 560), (360, 610), (425, 650), (510, 685), (590, 725), (660, 770), (750, 800), (830, 835), (915, 835), (1010, 865), (1080, 880),
    (1185, 920),
    (145, 585), (215, 645), (300, 690), (375, 735), (450, 765), (540, 800), (615, 860), (685, 890), (765, 940), (822, 980), (890, 1005), (985, 1050),
    (960, 940), (1030, 965), (1135, 995), (1072, 1095),
]
PLAY, PLAY_SIZE = (-829.6, 751.0), (6.4, 4.8)  # playground: centre, sides along the model's axes
PLATE = (-811.2, 776.4)  # in the wedge of earth where three paths meet; it is read looking towards corso Cosenza
A0 = math.atan2(16.2, 27.3)  # the court's long side, from east towards south
ALONG, FRONT = (math.cos(A0), math.sin(A0)), (-math.sin(A0), math.cos(A0))
C = (-818.0, 754.0)  # pivot
GROUND, PATH_Z, KERB_Z, COURT_Z = 0.06, 0.075, 0.115, 0.085
EARTH, PAVING, CONCRETE, WHITE = 'M_Ground_Planes', 'M_Paving_Blocks', 'M_Concrete_Stadium', 'M_Road_Paint_White'
GREEN, GREY, BLACK = 'M_Metal_DarkGreen', 'M_Metal_Grey', 'M_Metal_Black'


def xy(p):
    """[east, south] -> the model's x, y."""
    d = (p[0] - C[0], p[1] - C[1])
    return d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1])


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def inside(p, ring):
    hit = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def edge_dist(p, ring):
    return min(seg_dist(p, a, b) for a, b in zip(ring, ring[1:] + ring[:1]))


def path_gap(p, skip=None):
    """Distance from the nearest edge of a path (negative: on it)."""
    return min(seg_dist(p, a, b) - w / 2 for k, (w, pts) in enumerate(PATHS) if k != skip for a, b in zip(pts, pts[1:]))


# ---- the mesh ----

def flat(a, ring, z, mat):
    """Horizontal polygon facing up (ring in [east, south])."""
    pts = [(*xy(p), z) for p in ring]
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    a.quad(pts if area > 0 else pts[::-1], mat)


def paths(a):
    for k, (w, pts) in enumerate(PATHS):
        z = PATH_Z + 0.0012 * k  # they overlap at the junctions
        for p, q in zip(pts, pts[1:]):
            d = math.dist(p, q)
            n = (-(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2)
            flat(a, [(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]), (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])], z, PAVING)
        for j, p in enumerate(pts[1:-1] if k != 1 else pts):
            flat(a, [(p[0] + w / 2 * math.cos(t * math.pi / 8), p[1] + w / 2 * math.sin(t * math.pi / 8)) for t in range(16)],
                 z + 0.0004 * (1 + j % 2), PAVING)
        # kerbs, only where the edge does not fall on another path
        for p, q in zip(pts, pts[1:]):
            d = math.dist(p, q)
            u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
            for s in (1, -1):
                off = w / 2 + 0.04
                run, step = None, 0.2
                for i in range(int(d / step) + 2):
                    t = min(i * step, d)
                    e = (p[0] + u[0] * t - u[1] * s * off, p[1] + u[1] * t + u[0] * s * off)
                    own = min(seg_dist(e, m, n) for m, n in zip(pts, pts[1:]))
                    good = i * step < d and path_gap(e, k) > 0.02 and own > w / 2 and inside(e, PARK)
                    if good and run is None:
                        run = e
                    elif not good and run is not None:
                        length = math.dist(run, e)
                        if length > 0.35:
                            mid = ((run[0] + e[0]) / 2, (run[1] + e[1]) / 2)
                            turn = -math.degrees(math.atan2(u[1], u[0]) - A0)
                            top = KERB_Z - 0.0015 * k - 0.0007 * (s > 0)  # they cross at the corners
                            a.box((length, 0.08, top), (*xy(mid), top / 2), CONCRETE, rot=(0, 0, turn))
                        run = None


def court(a):
    """Concrete slab, lines of a 28 x 15 m basketball court fitted to it, hoops, 4 m fence with two gates, floodlights."""
    pts = [xy(p) for p in COURT]
    x0, x1 = (pts[0][0] + pts[3][0]) / 2, (pts[1][0] + pts[2][0]) / 2
    y0, y1 = (pts[2][1] + pts[3][1]) / 2, (pts[0][1] + pts[1][1]) / 2
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a.box((x1 - x0, y1 - y0, COURT_Z), (cx, cy, COURT_Z / 2), CONCRETE)
    z, t = COURT_Z + 0.004, 0.05
    hx, hy = 14.0, 7.5

    def line(p, q):
        d = math.dist(p, q)
        n = (-(q[1] - p[1]) / d * t / 2, (q[0] - p[0]) / d * t / 2)
        a.quad([(cx + p[0] - n[0], cy + p[1] - n[1], z), (cx + q[0] - n[0], cy + q[1] - n[1], z),
                (cx + q[0] + n[0], cy + q[1] + n[1], z), (cx + p[0] + n[0], cy + p[1] + n[1], z)], WHITE)

    def arc(o, r, a0, a1, n):
        ring = [(o[0] + r * math.cos(a0 + (a1 - a0) * i / n), o[1] + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        for p, q in zip(ring, ring[1:]):
            line(p, q)
    for s in (-1, 1):
        line((-hx, s * hy), (hx, s * hy))
        line((s * hx, -hy), (s * hx, hy))
        for y in (-2.45, 2.45):  # the key
            line((s * hx, y), (s * (hx - 5.8), y))
        line((s * (hx - 5.8), -2.45), (s * (hx - 5.8), 2.45))
        back = math.pi if s > 0 else 0
        arc((s * (hx - 5.8), 0), 1.8, back - math.pi / 2, back + math.pi / 2, 14)
        bend = math.asin(6.6 / 6.75)  # three-point line
        arc((s * (hx - 1.575), 0), 6.75, back - bend, back + bend, 26)
        for y in (-6.6, 6.6):
            line((s * hx, y), (s * (hx - 1.575 - 6.75 * math.cos(bend)), y))
        # hoop: post behind the end line, arm, backboard, ring
        px = cx + s * (hx + 0.55)
        a.cyl(0.075, 3.3, (px, cy, 1.65), GREY, seg=12)
        a.tube([(px, cy, 3.2), (px - s * 0.7, cy, 3.45), (px - s * 1.62, cy, 3.4)], 0.05, GREY, seg=8)
        a.tube([(px, cy, 2.5), (px - s * 1.62, cy, 3.1)], 0.035, GREY, seg=8)
        bx = px - s * 1.68
        a.box((0.03, 1.8, 1.05), (bx, cy, 3.4), 'M_Paint_White', bevel=0.006)
        for size, dz in (((0.006, 1.7, 0.05), 0.48), ((0.006, 1.7, 0.05), -0.48), ((0.006, 0.59, 0.05), 0.18), ((0.006, 0.59, 0.05), -0.23)):
            a.box(size, (bx - s * 0.018, cy, 3.4 + dz), BLACK)
        for y in (-0.27, 0.27):
            a.box((0.006, 0.05, 0.41), (bx - s * 0.018, cy + y, 3.375), BLACK)
        ox = bx - s * 0.375
        a.tube([(ox + 0.225 * math.cos(k * math.pi / 10), cy + 0.225 * math.sin(k * math.pi / 10), 3.05 + COURT_Z) for k in range(20)],
               0.01, 'M_Paint_Red', seg=6, closed=True)
        for k in range(10):  # chain net
            u, v = k * math.pi / 5, (k + 0.5) * math.pi / 5
            a.tube([(ox + 0.22 * math.cos(u), cy + 0.22 * math.sin(u), 3.13), (ox + 0.14 * math.cos(v), cy + 0.14 * math.sin(v), 2.75)],
                   0.004, GREY, seg=3)
        a.collide((0.3, 0.3, 3.3), (px, cy, 1.65))
        a.collide((0.1, 1.8, 1.05), (bx, cy, 3.4))
    # fence just outside the slab; gates (gaps of 1.6 m) in the middle of the long north side and at the south-east corner
    o, h = 0.12, 4.0
    fx0, fx1, fy0, fy1 = x0 - o, x1 + o, y0 - o, y1 + o
    sides = [((fx0, fy1), (cx - 0.8, fy1)), ((cx + 0.8, fy1), (fx1, fy1)), ((fx1, fy1), (fx1, fy0 + 2.4)), ((fx1, fy0 + 0.8), (fx1, fy0)),
             ((fx1, fy0), (fx0, fy0)), ((fx0, fy0), (fx0, fy1))]
    posts = set()
    for p, q in sides:
        d = math.dist(p, q)
        n = max(1, round(d / 2.6))
        u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
        along_x = abs(u[0]) > 0.5
        for i in range(n + 1):
            posts.add((round(p[0] + u[0] * d * i / n, 3), round(p[1] + u[1] * d * i / n, 3)))
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        for k in range(1, 20):
            a.box((d, 0.006, 0.006) if along_x else (0.006, d, 0.006), (*mid, 0.1 + 0.2 * k), GREEN)
        for zz in (0.12, 2.0, h):
            a.box((d, 0.035, 0.035) if along_x else (0.035, d, 0.035), (*mid, zz), GREEN)
        for i in range(1, int(d / 0.1)):
            a.cyl(0.0035, h - 0.12, (p[0] + u[0] * 0.1 * i, p[1] + u[1] * 0.1 * i, h / 2 + 0.06), GREEN, seg=3, cap=False)
        a.collide((d, 0.1, h) if along_x else (0.1, d, h), (*mid, h / 2))
    for p in posts:
        a.box((0.06, 0.06, h + 0.06), (*p, h / 2 + 0.03), GREEN)
    for x, y in ((cx, fy1), (fx1, fy0 + 1.6)):  # lintel over the gates
        a.box((1.6, 0.05, 0.05) if y == fy1 else (0.05, 1.6, 0.05), (x, y, 2.2), GREEN)
        if y == fy1:
            for k in range(1, 16):
                a.cyl(0.0035, h - 2.2, (x - 0.8 + 0.1 * k, y, (h + 2.2) / 2), GREEN, seg=3, cap=False)
            a.box((1.6, 0.035, 0.035), (x, y, h), GREEN)
        else:
            for k in range(1, 16):
                a.cyl(0.0035, h - 2.2, (x, y - 0.8 + 0.1 * k, (h + 2.2) / 2), GREEN, seg=3, cap=False)
            a.box((0.035, 1.6, 0.035), (x, y, h), GREEN)
    for x in (cx - 9, cx + 9):
        for y, s in ((fy0 - 0.35, 1), (fy1 + 0.35, -1)):
            a.lathe([(0.12, 0), (0.12, 0.05), (0.08, 0.08), (0.05, 8.0), (0.0, 8.02)], (x, y, 0), GREY, seg=12)
            a.box((1.1, 0.06, 0.06), (x, y, 7.9), GREY)
            for k in (-0.35, 0.35):
                a.box((0.42, 0.12, 0.32), (x + k, y + s * 0.14, 7.85), BLACK, bevel=0.015, rot=(-s * 35, 0, 0))
                a.box((0.36, 0.01, 0.26), (x + k, y + s * 0.19, 7.815), 'M_Light_White', rot=(-s * 35, 0, 0))
            a.collide((0.2, 0.2, 8), (x, y, 4))


def playground(a, at=None):
    x, y = at or xy(PLAY)
    w, d = PLAY_SIZE
    a.box((w, d, 0.10), (x, y, 0.05), 'M_Rubber_Play')
    for size, at in (((w + 0.2, 0.1, 0.13), (0, d / 2 + 0.05)), ((w + 0.2, 0.1, 0.13), (0, -d / 2 - 0.05)),
                     ((0.1, d, 0.13), (w / 2 + 0.05, 0)), ((0.1, d, 0.13), (-w / 2 - 0.05, 0))):
        a.box(size, (x + at[0], y + at[1], 0.065), CONCRETE)
    # tower with roof, ladder and slide
    tx, ty, deck = x - 1.9, y + 0.8, 1.25
    for sx in (-0.5, 0.5):
        for sy in (-0.5, 0.5):
            a.box((0.09, 0.09, 2.5), (tx + sx, ty + sy, 1.25), 'M_Paint_Blue', bevel=0.01)
    a.box((1.05, 1.05, 0.05), (tx, ty, deck), 'M_Wood_Bench')
    for s in (-1, 1):
        a.box((0.9, 0.03, 0.6), (tx, ty + s * 0.5, deck + 0.42), 'M_Paint_Red' if s > 0 else 'M_Paint_Teal', bevel=0.008)
        a.prism([(-0.02, 0), (0.70, -0.42), (0.70, -0.37), (-0.02, 0.05)] if s > 0 else [(0.02, 0), (-0.70, -0.42), (-0.70, -0.37), (0.02, 0.05)],
                1.3, 'M_Paint_Red', axis='y', at=(tx, ty, 2.85))
    for k in range(5):
        a.cyl(0.018, 0.7, (tx - 0.62 - 0.09 * (4 - k) * 0.6, ty, 0.25 + 0.24 * k), GREY, axis='y', seg=8)
    for s in (-0.35, 0.35):
        a.tube([(tx - 0.92, ty + s, 0.08), (tx - 0.56, ty + s, 1.35), (tx - 0.50, ty + s, 1.9)], 0.022, GREY, seg=8)
    slide = [(0.5, deck + 0.03), (0.75, deck - 0.02), (2.3, 0.42), (2.65, 0.32), (2.95, 0.31)]
    a.grid([[(tx + u, ty + v, w + (0.16 if abs(v) > 0.24 else 0)) for v in (-0.27, -0.23, 0.23, 0.27)] for u, w in slide], 'M_Metal_Grey', flip=True)
    a.grid([[(tx + u, ty + v, w - 0.012 + (0.16 if abs(v) > 0.24 else 0)) for v in (-0.27, -0.23, 0.23, 0.27)] for u, w in slide], 'M_Metal_Grey')
    a.box((0.06, 0.4, 0.3), (tx + 2.7, ty, 0.16), GREY)
    a.collide((1.2, 1.2, 2.6), (tx, ty, 1.3)).collide((1.3, 0.55, 0.9), (tx + 1.2, ty, 0.45))
    # two spring riders
    for sx, sy, paint in ((-0.9, -1.4, 'M_Paint_Teal'), (1.6, -1.3, 'M_Paint_Red')):
        px, py = x + sx, y + sy
        coil = [(px + 0.09 * math.cos(t * math.pi / 5), py + 0.09 * math.sin(t * math.pi / 5), 0.12 + 0.0085 * t) for t in range(41)]
        a.tube(coil, 0.014, BLACK, seg=5)
        a.prism([(-0.42, 0.46), (0.30, 0.46), (0.46, 0.62), (0.50, 0.92), (0.34, 1.0), (0.22, 0.78), (-0.20, 0.74), (-0.44, 0.88), (-0.5, 0.7)],
                0.05, paint, axis='y', at=(px, py, 0), bevel=0.01)
        a.box((0.36, 0.28, 0.04), (px - 0.02, py, 0.77), 'M_Rubber_Black', bevel=0.012)
        a.cyl(0.014, 0.44, (px + 0.27, py, 0.9), GREY, axis='y', seg=8)
        a.collide((0.9, 0.35, 0.9), (px, py, 0.45))


def plate(a):
    """White marble plate with cut corners on a marble post, leaning towards the reader."""
    x, y = xy(PLATE)
    look = (-math.cos(math.radians(27.9)), -math.sin(math.radians(27.9)))  # the reader looks along the long path
    ux, uy = xy((C[0] + look[0], C[1] + look[1]))
    turn = math.atan2(uy, ux) - math.pi / 2  # local +y = away from the reader
    m = nt.Matrix.Translation((x, y, 0)) @ nt.Matrix.Rotation(turn, 4, 'Z')
    tilt = m @ nt.Matrix.Translation((0, 0, 0.92)) @ nt.Matrix.Rotation(math.radians(38), 4, 'X')

    def add(points_faces, mat, matrix, uv='box'):
        b = nt.bmesh.new()
        vs = [b.verts.new(p) for p in points_faces[0]]
        for f in points_faces[1]:
            b.faces.new([vs[i] for i in f])
        nt.bmesh.ops.recalc_face_normals(b, faces=b.faces)
        nt.bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        a._add(b, mat, matrix, smooth=False, uv=uv)

    def slab(outline, z0, z1):
        n = len(outline)
        return ([(*p, z0) for p in outline] + [(*p, z1) for p in outline],
                [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    w, h, c = 0.40, 0.24, 0.05
    add(slab([(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)], -0.015, 0.015),
        'M_Marble_White', tilt)
    q = 0.075
    add(slab([(-q, -q), (q, -q), (q, q), (-q, q)], 0, 0.845), 'M_Marble_White', m)
    for text, size, up in (('GIARDINO', 0.052, 0.155), ('TINA ANSELMI', 0.085, 0.065), ('1927 - 2016', 0.052, -0.02),
                           ('PRIMA DONNA MINISTRA', 0.054, -0.115), ('PARTIGIANA', 0.054, -0.18)):
        curve = bpy.data.curves.new('text', 'FONT')
        curve.body, curve.size, curve.align_x, curve.resolution_u = text, size, 'CENTER', 2
        ob = bpy.data.objects.new('text', curve)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        add(([(v.co.x, v.co.y + up - size * 0.25, 0.0162) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]), 'M_Paint_Black', tilt)
        bpy.data.objects.remove(ob)
    a.collide((0.5, 0.5, 1.15), (x, y, 0.575))


def garden():
    a = Asset(NAME, 'Landmarks', 60000)
    flat(a, PARK, GROUND, EARTH)
    for p, q in zip(PARK, PARK[1:] + PARK[:1]):  # its low side, closed down to the street
        (x0, y0), (x1, y1) = xy(p), xy(q)
        a.quad([(x0, y0, 0), (x1, y1, 0), (x1, y1, GROUND), (x0, y0, GROUND)], EARTH, both=True)
    paths(a)
    court(a)
    playground(a)
    plate(a)
    # the ground one walks on: strips across the garden, each as long as the garden is there
    ring = [xy(p) for p in PARK]
    lo, hi = min(p[0] for p in ring), max(p[0] for p in ring)
    n = 24
    for i in range(n):
        x0, x1 = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
        spans = []
        for x in (x0 + 0.01, x1 - 0.01):
            ys = [p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]) for p, q in zip(ring, ring[1:] + ring[:1]) if (p[0] > x) != (q[0] > x)]
            spans.append((min(ys), max(ys)))
        y0, y1 = max(s[0] for s in spans), min(s[1] for s in spans)
        if y1 - y0 > 0.5:
            a.collide((x1 - x0, y1 - y0, PATH_Z), ((x0 + x1) / 2, (y0 + y1) / 2, PATH_Z / 2))
    return a


def hedge():
    """Evergreen bush, 2 m long: leaf cards around a dark core. Rows of them make a hedge."""
    a = Asset('SM_Hedge_Park', 'Trees', 6000)
    rnd = random.Random(12)
    a.box((1.7, 0.7, 1.75), (0, 0, 0.9), GREEN, bevel=0.25, seg=2)
    a.crown = ((0, 0, 1.0), (1.05, 0.6, 1.1))
    for _ in range(900):
        # a point on a rounded box, the card turned outwards with some disorder
        t, v = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.02, 1)
        ex = 0.45
        c, s = math.cos(t), math.sin(t)
        k = min(1, (1.0 - v) * 5 + 0.35) if v > 0.87 else 1
        x = math.copysign(abs(c) ** ex, c) * 0.92 * k
        y = math.copysign(abs(s) ** ex, s) * 0.44 * k
        z = 0.12 + v * 1.8
        centre = nt.Vector((x, y, z))
        out = nt.Vector((x * 0.4, y * 1.6, (z - 1.0) * 0.5 + 0.2)).normalized()
        out = (out + nt.Vector([rnd.uniform(-0.5, 0.5) for _ in range(3)])).normalized()
        side = nt.Vector((rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 1)).cross(out).normalized()
        up = out.cross(side)
        r = rnd.uniform(0.17, 0.27)
        pts = [centre + side * i * r + up * j * r for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        a.quad([tuple(p) for p in pts], 'M_Leaves_Tilia', uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    return a.collide((1.9, 0.9, 1.9), (0, 0, 0.95))


# ---- what stands in it ----

def props():
    """{asset: [[east, south, degrees of the front, scale]]}, as in unreal/import/santa_rita_scatter.json."""
    rnd = random.Random(1927)
    out = {k: [] for k in ('SM_Tree_Platanus_A', 'SM_Bench_Turin', 'SM_Bin_Street', 'SM_Lamp_Turin_A', 'SM_Hedge_Park')}
    taken = []
    w, d = PLAY_SIZE
    play = [(PLAY[0] + ALONG[0] * i * w / 2 + FRONT[0] * j * d / 2, PLAY[1] + ALONG[1] * i * w / 2 + FRONT[1] * j * d / 2)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    def put(name, p, angle, scale=None, room=0.8):
        out[name].append([round(p[0], 2), round(p[1], 2), round(math.degrees(angle) % 360, 1)] + ([round(scale, 2)] if scale else []))
        taken.append((p, room))
    for x, y in TREES:
        p = [x / 10 - 890, y / 10 + 693]
        for _ in range(40):  # crowns hide the trunks in the photo: off the paths, the court, the building, the playground
            push = [0.0, 0.0]
            for w, pts in PATHS:
                for a, b in zip(pts, pts[1:]):
                    push = away(p, a, b, w / 2 + 0.75, push)
            for ring, gap in ((COURT, 1.0), (BUILDING, 1.3), (play, 0.8)):
                for a, b in zip(ring, ring[1:] + ring[:1]):
                    push = away(p, a, b, gap, push)
            if push == [0.0, 0.0]:
                break
            p = [p[0] + push[0] * 0.5, p[1] + push[1] * 0.5]
        assert not any(inside(p, r) or edge_dist(p, r) < 0.6 for r in (COURT, BUILDING, play)) and path_gap(p) > 0.4, p
        assert all(math.dist(p, q) > 2.5 for q, _r in taken), p
        put('SM_Tree_Platanus_A', p, rnd.uniform(0, 6.283), rnd.uniform(0.72, 0.95), 0.9)

    def along(k, i, t, side, off):
        """Beside path k, segment i, t metres from its start: the point and the direction that looks at the path."""
        w, pts = PATHS[k]
        a, b = pts[i], pts[i + 1]
        d = math.dist(a, b)
        u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        n = (-u[1] * side, u[0] * side)
        o = w / 2 + off
        return (a[0] + u[0] * t + n[0] * o, a[1] + u[1] * t + n[1] * o), math.atan2(-n[1], -n[0])

    def free(p, r):
        return (inside(p, PARK) and edge_dist(p, PARK) > 0.4 and path_gap(p) > 0.2 and not inside(p, COURT) and edge_dist(p, COURT) > 0.7
                and edge_dist(p, BUILDING) > 0.8 and not inside(p, play) and edge_dist(p, play) > 0.7 and all(math.dist(p, q) > r + s for q, s in taken))
    # the plate, and the two benches and the bin next to it as in the photos
    taken.append((PLATE, 1.0))
    # lamps, then benches (a bin beside every other one), at regular steps with a small shift where a tree is in the way
    for name, step, off, room in (('SM_Lamp_Turin_A', 24.0, 0.45, 0.3), ('SM_Bench_Turin', 11.0, 0.5, 0.95)):
        side, count = 1, 0
        for k in (0, 2, 3, 5):
            pts = PATHS[k][1]
            for i in range(len(pts) - 1):
                length = math.dist(pts[i], pts[i + 1])
                t = step * 0.4
                while t < length - 1.5:
                    for shift in (0, 1, -1, 2, -2, 3, -3):
                        p, look = along(k, i, t + shift, side, off)
                        if 1 < t + shift < length - 1 and free(p, room):
                            put(name, p, look, room=room)
                            count += 1
                            side = -side
                            if name == 'SM_Bench_Turin' and count % 2:
                                q, look = along(k, i, t + shift + 1.6, -side, 0.45)
                                if free(q, 0.3):
                                    put('SM_Bin_Street', q, look, room=0.3)
                            break
                    t += step
    # hedge south of the court (a dark line 12 m long in the aerial photo) and the bushes at the end of the long path
    a, b = (-855.6, 746.6), (-845.2, 753.2)
    for k in range(6):
        t = (k + 0.5) / 6
        put('SM_Hedge_Park', (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), A0 + math.pi / 2, 1.0)
    for e, s, turn, k in ((-877.0, 748.6, 0.5, 1.15), (-875.2, 749.9, 0.9, 1.25), (-878.7, 747.0, 0.4, 1.05)):
        put('SM_Hedge_Park', (e, s), turn + math.pi / 2, k)
    return {k: v for k, v in out.items() if v}


def away(p, a, b, gap, push):
    d = seg_dist(p, a, b)
    if d >= gap:
        return push
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    n = (p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    k = (gap - d + 0.05) / (d or 1)
    return [push[0] + n[0] * k, push[1] + n[1] * k]


def main():
    nt.reset()
    a, h = garden(), hedge()
    for o in (a, h):
        o.export()
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    old['landmarks'][NAME] = dict(at=list(C), front=[round(v, 4) for v in FRONT])
    old.setdefault('props', {})[NAME] = dict(instead=[list(p) for p in PARK], instances=props())
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')
    a.place()
    h.place((0, -45, 0))
    x, y = xy(PLATE)
    nt.studio((x - 0.6, y + 0.2, 0.9), (x + 1.35, y - 0.35, 1.75), 35, sun=(50, 0, 150))
    nt.render(nt.ART / 'renders' / 'A7_Tina_Anselmi_Plate.jpg', (1100, 750), 20)
    x, y = xy(PLAY)
    nt.camera((x, y, 0.8), (x + 5.5, y - 6.5, 2.6), 32)
    nt.render(nt.ART / 'renders' / 'A7_Tina_Anselmi_Playground.jpg', (1100, 750), 20)
    nt.camera((0, -45, 1.0), (2.6, -49.0, 1.7), 40)
    nt.render(nt.ART / 'renders' / 'A7_Hedge.jpg', (900, 700), 20)
    nt.save('Giardino_Tina_Anselmi')
    nt.write_qa('A7_Tina_Anselmi', [a, h])


if __name__ == '__main__':
    main()
