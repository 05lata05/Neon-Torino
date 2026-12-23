"""Via San Marino 11: the block of flats, its open ground floor, the inner garden and the garage under it (A7).

    blender --background --python art/tools/build_san_marino_11.py     (or plain Python with bpy)
    node tools/export_gltf.mjs                                          (afterwards: hides the generated block, opens the ground)
    python tools/street_scene.py --layout                               (puts its cedars, bushes, benches and parked cars in the game)

Real data, OpenStreetMap (metres [east, south] from the export's origin): the outline (way 287706745: two ends that stand
3 m forward of a recessed middle), 8 levels, staircases A, B, C and the entrance no. 11 at their address points, the
driveways 11a and 11b in the gaps beside the neighbours (no. 5 and no. 21).
From the aerial photos (Regione Piemonte 2010, Geoportale Nazionale 2012; looked at, not copied): hipped tiled roofs on the
two ends, set-back top floor with terraces in between, the white fence along the street, the drive that goes down from 11b
and turns behind the building, the wall between garden and lawn, the lawn on the garage with its four skylights and the
long white wall, the U-shaped paved terrace, where the big conifers stand.
From the photos of a sale notice of the building (list in art/refs/README.md): red brick, travertine balconies with splayed
ends and low white railings, two and two joined by a solid parapet over the small windows, a continuous band on the first
floor; seven or eight steps going DOWN from the sidewalk to the open ground floor on travertine pillars; white fence and gate, stairlift, the number on
the pillar; on the garden side balconies with upright bars, green awnings, a grey path between bushes under the cedars.
Invented details (no source shows them): everything underground (garage, its boxes and columns, the corridor of the cellars
and its stairs), slope and width of the ramp, the lobbies of the staircases and the porter's lodge, depths and heights that
are not multiples of a storey, the pattern of balconies floor by floor, steps from the garden to the lawn, bushes, benches,
lamps. The generated neighbours stand closer to the street than the real ones: the fence is 2.6 m in front of the outline.
The flats cannot be entered. No names on the bell panel or on the letterboxes.

Frame: x along the street towards no. 21 (north-west), y away from the street, z = 0 the street; pivot on the outline, in
the middle of the front. The trees, benches, cars are not in the mesh: they go in art/placements.json (`props`).
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

NAME = 'SM_Via_San_Marino_11'
C = (96.9, 1171.25)  # pivot
A0 = math.atan2(40.5, 52)  # the front, from east towards south
FRONT = (math.sin(A0), -math.cos(A0))
ALONG = (FRONT[1], -FRONT[0])  # the model's +X

BRICK, STONE, PLASTER, CREAM = 'M_Brick_Turin', 'M_Travertine', 'M_Plaster_White', 'M_Plaster_Cream'
WHITE, GREY, BLACK, GREEN = 'M_Paint_White', 'M_Metal_Grey', 'M_Metal_Black', 'M_Metal_DarkGreen'
WOOD, GLASS, TILES, FLAT = 'M_Wood_Bench', 'M_Glass_Dark', 'M_RoofTiles_Coppi', 'M_Roof_Flat'
CONCRETE, ASPHALT, EARTH, GRASS = 'M_Concrete_Stadium', 'M_Asphalt_Sidewalk', 'M_Ground_Planes', 'M_Grass_Park'
FLOOR, LIGHT, LINE, AWNING = 'M_Luserna_Stone', 'M_Light_White', 'M_Road_Paint_White', 'M_Cloth_Green'

X0, X1 = -33.0, 32.6            # ends of the building
W0, W1 = -21.9, 24.3            # the recessed middle
MID, BACK = 3.0, 16.0           # its front, the back
LOW = -1.28                     # open ground floor and garden
CEIL, FIRST, STOREY = 1.75, 2.0, 3.05
TOP = FIRST + 7 * STOREY        # floor of the set-back storey
EAVES = TOP + 2.75
FENCE = -2.6
DOOR = (-0.7, 2.7)              # entrance no. 11: gap in the fence and androne
RAMP = (32.8, 36.4)
RAMP_Y = (-1.5, 26.0)
DEEP = -3.6                     # garage
LAWN = 35.0                     # the wall between garden and lawn
END = 60.0
ROOF_IN = -0.6                  # ceiling of the garage
G0, G1, GY = 5.8, 37.2, 52.7    # garage
CELLAR = (7.2, 8.8)             # corridor and stairs down
DOWN = (7.4, 11.04)
HALLS = {'A': (-24.8, -19.2), 'B': (3.2, 9.0), 'C': (18.2, 23.8)}
LODGE = (-6.0, -1.6)
CEDARS = [(22.8, 27.6, 1.0), (7.0, 27.3, 0.95), (12.6, 31.6, 0.8), (-12.2, 26.9, 1.05), (-9.0, 31.6, 0.8), (-28.1, 30.6, 0.95)]
DOMES = [(30.6, 41.0), (30.8, 49.0), (12.8, 41.1), (12.9, 49.2)]


def world(x, y):
    """The model's x, y -> [east, south]."""
    return C[0] + ALONG[0] * x - FRONT[0] * y, C[1] + ALONG[1] * x - FRONT[1] * y


def heading(x, y):
    """Direction (x, y) of the model -> degrees from east towards south."""
    e, s = ALONG[0] * x - FRONT[0] * y, ALONG[1] * x - FRONT[1] * y
    return round(math.degrees(math.atan2(s, e)) % 360, 1)


# ---- pieces ----

def face(a, pts, out, mat):
    """Flat polygon that looks towards `out`."""
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[1]))
    a.quad(pts if n.dot(Vector(out)) > 0 else pts[::-1], mat)


def span(a, x, y, z, mat, solid=False, bevel=0.0):
    """Box from its limits."""
    size = [abs(v[1] - v[0]) for v in (x, y, z)]
    at = [(v[0] + v[1]) / 2 for v in (x, y, z)]
    if mat:
        a.box(size, at, mat, bevel=bevel)
    if solid:
        a.collide(size, at)


class Side:
    """A wall seen from outside: u along it, z up, d out of it."""

    def __init__(self, axis, at, out):
        self.axis, self.at, self.out = axis, at, out

    def p(self, u, z, d=0.0):
        v = self.at + self.out * d
        return (u, v, z) if self.axis == 'x' else (v, u, z)

    @property
    def normal(self):
        return (0, self.out, 0) if self.axis == 'x' else (self.out, 0, 0)

    def box(self, a, u, z, d, mat, solid=False, bevel=0.0):
        p, q = self.p(u[0], z[0], d[0]), self.p(u[1], z[1], d[1])
        span(a, (p[0], q[0]), (p[1], q[1]), (p[2], q[2]), mat, solid, bevel)

    def wall(self, a, u0, u1, z0, z1, holes, mat=BRICK):
        """Plain wall with rectangular holes (u0, u1, z0, z1), one strip per row of holes."""
        zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
        for lo, hi in zip(zs, zs[1:]):
            row = sorted((h[0], h[1]) for h in holes if h[2] < hi - 1e-6 and h[3] > lo + 1e-6)
            u = u0
            for b, e in row + [(u1, u1)]:
                if b - u > 1e-6:
                    face(a, [self.p(u, lo), self.p(b, lo), self.p(b, hi), self.p(u, hi)], self.normal, mat)
                u = e

    def window(self, a, u0, u1, z0, z1, shutter, door=False):
        """Hole 16 cm deep, brown frame, dark glass, roller shutter lowered by `shutter` (0-1), stone sill."""
        s = 0.16
        for pts, n in (([(u0, z0, 0), (u0, z1, 0), (u0, z1, -s), (u0, z0, -s)], 1), ([(u1, z0, 0), (u1, z1, 0), (u1, z1, -s), (u1, z0, -s)], -1)):
            out = (n, 0, 0) if self.axis == 'x' else (0, n, 0)
            face(a, [self.p(*q) for q in pts], out, BRICK)
        face(a, [self.p(u0, z1, 0), self.p(u1, z1, 0), self.p(u1, z1, -s), self.p(u0, z1, -s)], (0, 0, -1), BRICK)
        face(a, [self.p(u0, z0, -s), self.p(u1, z0, -s), self.p(u1, z1, -s), self.p(u0, z1, -s)], self.normal, GLASS)
        t = 0.07
        bars = [(u0, u0 + t, z0, z1), (u1 - t, u1, z0, z1), (u0 + t, u1 - t, z1 - t, z1), (u0 + t, u1 - t, z0, z0 + (0.28 if door else t))]
        if u1 - u0 > 1.0:
            m = (u0 + u1) / 2
            bars.append((m - 0.05, m + 0.05, z0 + t, z1 - t))
        for b in bars:
            self.box(a, b[:2], b[2:], (-s, -s + 0.05), WOOD)
        if shutter > 0.02:
            self.box(a, (u0 + 0.01, u1 - 0.01), (z1 - (z1 - z0) * shutter, z1), (-s + 0.05, -s + 0.08), CREAM)
        if not door:
            self.box(a, (u0 - 0.06, u1 + 0.06), (z0 - 0.05, z0), (-s, 0.05), STONE)


def rail(a, p, q, z0, z1, mat, step, bar=0.02, posts=0.0, fancy=False):
    """Railing between two points, bars upright; fancy: the little cross-pieces of the street side."""
    d = math.dist(p, q)
    if d < 0.1:
        return
    along_x = abs(q[0] - p[0]) > abs(q[1] - p[1])
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    turn = (0, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
    straight = min(abs(q[0] - p[0]), abs(q[1] - p[1])) < 1e-3
    for z in (z0 + 0.03, z1 - 0.02):
        a.box((d, 0.04, 0.035), (*mid, z), mat, rot=turn)
    n = max(1, round(d / step))
    for i in range(1, n):
        x, y = p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n
        a.cyl(bar * 0.7, z1 - z0 - 0.07, (x, y, (z0 + z1) / 2), mat, seg=4, cap=False)
        if fancy and i % 2 and straight:
            size = (step * 0.9, 0.02, 0.03) if along_x else (0.02, step * 0.9, 0.03)
            a.box(size, (x, y, z0 + (z1 - z0) * (0.38 if i % 4 == 1 else 0.62)), mat)
    if posts:
        m = max(1, round(d / posts))
        for i in range(m + 1):
            a.box((0.06, 0.06, z1 - z0 + 0.06), (p[0] + (q[0] - p[0]) * i / m, p[1] + (q[1] - p[1]) * i / m, (z0 + z1) / 2 + 0.03), mat)


def text(a, body, size, at, look, mat=BLACK, smooth=1):
    """Flat letters on an upright surface; look: the direction they face (one of the model's axes)."""
    curve = bpy.data.curves.new('text', 'FONT')
    curve.body, curve.size, curve.align_x, curve.align_y, curve.resolution_u = body, size, 'CENTER', 'CENTER', smooth
    ob = bpy.data.objects.new('text', curve)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    n, up = Vector(look), Vector((0, 0, 1))
    right = up.cross(n)
    b = nt.bmesh.new()
    vs = [b.verts.new(Vector(at) + right * v.co.x + up * v.co.y) for v in me.vertices]
    for f in me.polygons:
        b.faces.new([vs[i] for i in f.vertices])
    nt.bmesh.ops.dissolve_limit(b, angle_limit=0.02, verts=b.verts, edges=b.edges)
    nt.bmesh.ops.triangulate(b, faces=b.faces)
    b.normal_update()
    wrong = [f for f in b.faces if f.normal.dot(n) < 0]
    nt.bmesh.ops.reverse_faces(b, faces=wrong)
    a._add(b, mat, None, smooth=False)
    bpy.data.objects.remove(ob)


def steps(a, x, y0, y1, z0, z1, n, mat, down=0.35):
    """Stairs across x from (y0, z0) to (y1, z1) in n risers; people walk on the slope of their collision."""
    rise, run = (z1 - z0) / n, (y1 - y0) / n
    base = min(z0, z1) - down
    for i in range(n):
        top = z0 + rise * (i + (1 if z1 > z0 else 0))
        if z1 < z0:
            top = z0 - abs(rise) * (i + 1)
        span(a, x, (y0 + run * i, y0 + run * (i + 1)), (base, top), mat)
    a.collide_hull([(u, y, z) for u in x for y, z in ((y0, z0), (y1, z1), (y0, base - 0.01), (y1, base))])


# ---- the building ----

def balcony(a, side, u0, u1, z, solid=False, back=False, splay=(True, True), depth=1.5):
    """Travertine balcony: slab, front with a low white railing on it, ends that open towards the wall. z: floor."""
    e0, e1 = (0.38 if splay[0] else 0.0), (0.38 if splay[1] else 0.0)
    ring = [side.p(u, 0, d)[:2] for u, d in ((u0 - e0, 0), (u1 + e1, 0), (u1, depth), (u0, depth))]
    if side.axis == 'y':
        ring = [(p[0], p[1]) for p in ring]
    a.prism(ring, 0.2, STONE, axis='z', at=(0, 0, z - 0.12))
    if back:  # garden side: upright bars all the way down
        pts = [side.p(u, 0, d)[:2] for u, d in ((u0 - e0, 0.03), (u0, depth - 0.05), (u1, depth - 0.05), (u1 + e1, 0.03))]
        for p, q in zip(pts, pts[1:]):
            rail(a, p, q, z, z + 1.02, WHITE, 0.13, bar=0.012)
        return
    high = 1.0 if solid else 0.55
    side.box(a, (u0, u1), (z - 0.25, z + high), (depth - 0.1, depth + 0.02), STONE)
    if solid:
        side.box(a, (u0, u1), (z + high, z + high + 0.05), (depth - 0.14, depth + 0.06), STONE)
    for (p, q), on in ((((u0 - e0, 0.0), (u0, depth)), splay[0]), (((u1 + e1, 0.0), (u1, depth)), splay[1])):
        if on:  # the end panel, taller than the front
            s, t = side.p(p[0], 0, p[1])[:2], side.p(q[0], 0, q[1])[:2]
            mid, d = ((s[0] + t[0]) / 2, (s[1] + t[1]) / 2), math.dist(s, t)
            a.box((d, 0.1, 1.32), (*mid, z + 0.41), STONE, rot=(0, 0, math.degrees(math.atan2(t[1] - s[1], t[0] - s[0]))))
    if not solid:
        rail(a, side.p(u0 + 0.06, 0, depth - 0.04)[:2], side.p(u1 - 0.06, 0, depth - 0.04)[:2], z + 0.55, z + 1.0, WHITE, 0.16, fancy=True)


# windows of a module 23.1 m wide (one staircase, two flats per floor), measured from its middle: (centre, width, kind)
MODULE = [(s * u, w, k) for s in (-1, 1) for u, w, k in ((3.0, 1.5, 'door'), (6.4, 1.5, 'door'), (9.0, 0.75, 'small'), (10.5, 0.75, 'small'))]
SEGMENT = (1.0, 8.0)  # the balcony of each flat, from the middle of the module


def openings(rnd, centre, z, module, lodge=False):
    out = []
    for u, w, kind in module:
        lo, hi = (0.02, 2.35) if kind == 'door' else (0.95, 2.35)
        shutter = rnd.choice([0.0, 0.0, 0.25, 0.5, 0.75, 1.0])
        out.append((centre + u - w / 2, centre + u + w / 2, z + lo, z + hi, shutter, kind == 'door'))
    return out


def dress(a, side, u0, u1, z0, z1, holes):
    side.wall(a, u0, u1, z0, z1, [h[:4] for h in holes])
    for h in holes:
        side.window(a, *h)


def awning(a, side, u0, u1, z, depth):
    p = [side.p(u0, z + 2.55, 0.05), side.p(u1, z + 2.55, 0.05), side.p(u1, z + 1.85, depth), side.p(u0, z + 1.85, depth)]
    a.quad(p, AWNING, both=True)
    q = [side.p(u0, z + 1.85, depth), side.p(u1, z + 1.85, depth), side.p(u1, z + 1.62, depth), side.p(u0, z + 1.62, depth)]
    a.quad(q, AWNING, both=True)


def building(a):
    rnd = random.Random(11)
    front, back = Side('x', MID, -1), Side('x', BACK, 1)
    centres = [(W0 + W1) / 2 - 11.55, (W0 + W1) / 2 + 11.55]
    # recessed middle, street side
    holes = [h for k in range(7) for c in centres for h in openings(rnd, c, FIRST + STOREY * k, MODULE)]
    dress(a, front, W0, W1, FIRST, TOP, holes)
    for k in range(7):
        z = FIRST + STOREY * k
        for c in centres:
            for s in (-1, 1):
                u0, u1 = sorted((c + s * SEGMENT[0], c + s * SEGMENT[1]))
                linked_in, linked_out = k in (0, 2, 5), k in (0, 3, 4)
                splay = [not linked_in, not linked_out] if s > 0 else [not linked_out, not linked_in]
                balcony(a, front, u0, u1, z, splay=splay)
            if k in (0, 2, 5):  # the parapet that joins the two flats
                balcony(a, front, c - SEGMENT[0], c + SEGMENT[0], z, solid=True, splay=(False, False))
        if k in (0, 3, 4):  # ... and the one over the small windows, between two staircases and at the ends
            joints = [(W0, centres[0] - 8.0), (centres[0] + 8.0, centres[1] - 8.0), (centres[1] + 8.0, W1)]
            for u0, u1 in joints:
                balcony(a, front, u0, u1, z, solid=True, splay=(False, False))
    # the two ends: 8 full storeys, a wide balcony each
    for x0, x1, turn in ((X0, W0, -1), (W1, X1, 1)):
        face_ = Side('x', 0.0, -1)
        c, half = (x0 + x1) / 2, (x1 - x0) / 2
        module = [(-half * 0.42, 1.5, 'door'), (half * 0.42, 1.5, 'door')] + ([(0.0, 0.75, 'small')] if half > 5 else [])
        rows = [h for k in range(8) for h in openings(rnd, c, FIRST + STOREY * k, module)]
        dress(a, face_, x0, x1, FIRST, EAVES, rows)
        for k in range(8):
            z = FIRST + STOREY * k
            wide = half - (0.42 if k % 3 else 1.2)
            balcony(a, face_, c - wide, c + wide, z, solid=False)
        # the short wall towards the recess, the end wall with the windows of the baths and kitchens
        inner = Side('y', x1 if turn < 0 else x0, 1 if turn < 0 else -1)
        inner.wall(a, 0, MID, FIRST, EAVES, [])
        inner.wall(a, MID, BACK, TOP, EAVES, [])
        outer = Side('y', x0 if turn < 0 else x1, -1 if turn < 0 else 1)
        rows = [h for k in range(8) for h in openings(rnd, 8.0, FIRST + STOREY * k, [(-3.5, 0.9, 'small'), (0.5, 0.75, 'small'), (4.0, 1.2, 'small')])]
        dress(a, outer, 0, BACK, FIRST, EAVES, rows)
        hip(a, x0, x1, 0, BACK, EAVES, 2.1)
        Side('x', BACK, 1).wall(a, x0, x1, TOP, EAVES, [(x0 + half - 0.75, x0 + half + 0.75, TOP + 0.95, TOP + 2.35)])
        back.window(a, x0 + half - 0.75, x0 + half + 0.75, TOP + 0.95, TOP + 2.35, 0.4)
    # garden side: long balconies with bars, some awnings
    doors = []
    spots = [(-27.5, 6.6), (-16.6, 7.4), (-6.2, 7.4), (4.6, 7.4), (15.0, 7.4), (25.9, 8.0)]
    for k in range(7):
        z = FIRST + STOREY * k
        for c, w in spots:
            doors += openings(rnd, c, z, [(-w * 0.27, 1.4, 'door'), (w * 0.27, 1.4, 'door')])
            balcony(a, back, c - w / 2, c + w / 2, z, back=True, depth=1.4)
            if rnd.random() < 0.38:
                awning(a, back, c - w / 2 + 0.3, c + w / 2 - 0.3, z, 1.55)
        for u in (-22.2, -11.4, -0.8, 9.8, 20.4):
            doors += openings(rnd, u, z, [(0, 0.8, 'small')])
    dress(a, back, X0, X1, FIRST, TOP, doors)
    # set-back top storey: tiled volumes with terraces between them
    face(a, [(W0, MID, TOP), (W1, MID, TOP), (W1, BACK, TOP), (W0, BACK, TOP)], (0, 0, 1), FLAT)
    front.box(a, (W0, W1), (TOP - 0.3, TOP + 1.0), (0.0, 1.5), None)
    front.box(a, (W0, W1), (TOP - 0.25, TOP + 0.95), (1.4, 1.52), STONE)
    front.box(a, (W0, W1), (TOP - 0.25, TOP), (0.0, 1.4), STONE)
    back.box(a, (W0, W1), (TOP, TOP + 1.0), (-0.12, 0.0), STONE)
    for x0, x1 in ((-17.6, -4.4), (4.0, 17.4)):
        y0, y1 = MID + 1.6, BACK - 1.2
        c = (x0 + x1) / 2
        dress(a, Side('x', y0, -1), x0, x1, TOP, EAVES, openings(rnd, c, TOP, [(-4.4, 1.5, 'door'), (0, 1.5, 'door'), (4.4, 1.5, 'door')]))
        dress(a, Side('x', y1, 1), x0, x1, TOP, EAVES, openings(rnd, c, TOP, [(-3.6, 1.4, 'door'), (3.6, 1.4, 'door')]))
        for x, o in ((x0, -1), (x1, 1)):
            Side('y', x, o).wall(a, y0, y1, TOP, EAVES, [])
        hip(a, x0, x1, y0, y1, EAVES, 1.5)
        for u in (x0 + 3, x1 - 2.5):
            a.box((1.1, 0.6, 1.9), (u, (y0 + y1) / 2 + 1.5, EAVES + 1.6), BRICK)
            a.box((1.3, 0.8, 0.1), (u, (y0 + y1) / 2 + 1.5, EAVES + 2.6), CONCRETE)
    # underside, stone band around the first floor
    for x0, x1, y0 in ((X0, W0, 0), (W0, W1, MID), (W1, X1, 0)):
        face(a, [(x0, y0, CEIL), (x1, y0, CEIL), (x1, BACK, CEIL), (x0, BACK, CEIL)], (0, 0, -1), PLASTER)
        Side('x', y0, -1).box(a, (x0, x1), (CEIL, FIRST), (-0.1, 0.03), STONE)
        a.collide((x1 - x0, BACK - y0, (EAVES if y0 == 0 else TOP) - CEIL), ((x0 + x1) / 2, (y0 + BACK) / 2, ((EAVES if y0 == 0 else TOP) + CEIL) / 2))
    back.box(a, (X0, X1), (CEIL, FIRST), (-0.1, 0.03), STONE)
    for x, o in ((W0, 1), (W1, -1)):
        Side('y', x, o).box(a, (0, MID), (CEIL, FIRST), (-0.1, 0.03), STONE)


def hip(a, x0, x1, y0, y1, z, h):
    """Hipped tiled roof with eaves of 40 cm."""
    o = 0.4
    x0, x1, y0, y1 = x0 - o, x1 + o, y0 - o, y1 + o
    w, d = x1 - x0, y1 - y0
    if w > d:
        r = [(x0 + d / 2, (y0 + y1) / 2, z + h), (x1 - d / 2, (y0 + y1) / 2, z + h)]
        sides = [[(x0, y0, z), (x1, y0, z), r[1], r[0]], [(x1, y1, z), (x0, y1, z), r[0], r[1]], [(x0, y1, z), (x0, y0, z), r[0]], [(x1, y0, z), (x1, y1, z), r[1]]]
    else:
        r = [((x0 + x1) / 2, y0 + w / 2, z + h), ((x0 + x1) / 2, y1 - w / 2, z + h)]
        sides = [[(x1, y0, z), (x1, y1, z), r[1], r[0]], [(x0, y1, z), (x0, y0, z), r[0], r[1]], [(x0, y0, z), (x1, y0, z), r[0]], [(x1, y1, z), (x0, y1, z), r[1]]]
    for s in sides:
        face(a, s, (0, 0, 1), TILES)
    span(a, (x0, x1), (y0, y1), (z - 0.14, z - 0.005), CONCRETE)


# ---- ground floor, entrance, fence ----

def ground_floor(a):
    f = (LOW - 0.17, LOW)
    # floor, around the opening of the stairs to the cellars
    for x, y in (((X0, X1), (FENCE + 0.2, DOWN[0])), ((X0, CELLAR[0]), (DOWN[0], DOWN[1])), ((CELLAR[1], X1), (DOWN[0], DOWN[1])), ((X0, X1), (DOWN[1], 18.6))):
        span(a, x, y, f, FLOOR, solid=True)
    for x in (X0 + 0.12, X1 - 0.12):  # end walls down to the garden
        span(a, (x - 0.12, x + 0.12), (0, BACK), (DEEP - 0.2 if x > 0 else LOW - 0.2, FIRST), BRICK, solid=True)
    span(a, (X1 - 0.24, X1), (FENCE, 0), (LOW - 0.2, 0.42), STONE, solid=True)
    # pillars
    rooms = list(HALLS.values()) + [LODGE]
    for x in [X0 + 0.5 + k * 5.07 for k in range(14)]:
        for y in (3.35, 9.4, 15.6):
            x_ = min(max(x, X0 + 0.5), X1 - 0.5)
            if DOOR[0] - 1.6 < x_ < DOOR[1] + 0.6:
                x_ = DOOR[0] - 0.45 if x_ < (DOOR[0] + DOOR[1]) / 2 else DOOR[1] + 0.32
            if y == 9.4 and any(r[0] - 0.4 < x_ < r[1] + 0.4 for r in rooms):
                continue
            span(a, (x_ - 0.24, x_ + 0.24), (y - 0.24, y + 0.24), (LOW, CEIL), STONE, solid=True)
    for x0, x1 in ((X0, W0), (W1, X1)):
        for x in (x0 + 0.5, (x0 + x1) / 2, x1 - 0.3):
            span(a, (x - 0.24, x + 0.24), (0.1, 0.58), (LOW, CEIL), STONE, solid=True)
    # ceiling lamps
    for x in (-29, -15, -9, 1, 12, 27.5):
        for y in (5.0, 13.6):
            a.box((0.5, 0.5, 0.07), (x, y, CEIL - 0.035), LIGHT, bevel=0.02)
    for name, (x0, x1) in HALLS.items():
        hall(a, name, x0, x1)
    lodge(a)
    # the androne: a strip of polished stone from the gate to the garden
    span(a, (DOOR[0] + 0.1, DOOR[1] - 0.1), (-0.2, BACK), (LOW, LOW + 0.012), 'M_Marble_White')


def hall(a, name, x0, x1):
    """Lobby of a staircase: glass towards the street and on the side of its open door, brick elsewhere; lift, letterboxes."""
    y0, y1, z0, z1 = 6.0, 13.8, LOW, CEIL
    side = x0 if abs(x0) < abs(x1) else x1  # the door looks towards the androne
    other = x1 if side == x0 else x0
    out = 1 if side == x1 else -1
    span(a, (other - 0.1, other + 0.1), (y0, y1), (z0, z1), BRICK, solid=True)
    span(a, (x0, x1), (y1 - 0.1, y1 + 0.1), (z0, z1), BRICK, solid=True)
    # glazed front
    for x in [x0 + (x1 - x0) * k / 4 for k in range(5)]:
        span(a, (x - 0.04, x + 0.04), (y0 - 0.04, y0 + 0.04), (z0, z1), GREY)
    for z in (z0 + 0.05, z0 + 1.0, z1 - 0.05):
        span(a, (x0, x1), (y0 - 0.03, y0 + 0.03), (z - 0.04, z + 0.04), GREY)
    span(a, (x0, x1), (y0 - 0.008, y0 + 0.008), (z0 + 0.09, z0 + 0.96), GLASS)
    a.collide((x1 - x0, 0.1, z1 - z0), ((x0 + x1) / 2, y0, (z0 + z1) / 2))
    # side with the door: open leaf, 1.2 m
    d0, d1 = 6.5, 7.7
    span(a, (side - 0.1, side + 0.1), (d1, y1), (z0, z1), BRICK, solid=True)
    span(a, (side - 0.1, side + 0.1), (y0, d0), (z0, z1), BRICK, solid=True)
    span(a, (side - 0.1, side + 0.1), (d0, d1), (z0 + 2.2, z1), BRICK, solid=True)
    for y in (d0 + 0.03, d1 - 0.03):
        span(a, (side - 0.11, side + 0.11), (y - 0.03, y + 0.03), (z0, z0 + 2.2), GREY)
    leaf = (side + out * 0.12, side + out * 1.2)
    span(a, leaf, (d0 - 0.05, d0 - 0.01), (z0 + 0.03, z0 + 0.35), GREY)
    span(a, leaf, (d0 - 0.05, d0 - 0.01), (z0 + 2.08, z0 + 2.17), GREY)
    for x in (leaf[0], leaf[1] - out * 0.07):
        span(a, (x, x + out * 0.07), (d0 - 0.05, d0 - 0.01), (z0 + 0.35, z0 + 2.08), GREY)
    text(a, 'SCALA ' + name, 0.26, (side + out * 0.108, d1 + 1.1, z0 + 2.3), (out, 0, 0))
    # back wall: lift and the door to the flats (closed)
    wall = Side('x', y1 - 0.1, -1)
    m = (x0 + x1) / 2 if name != 'B' else x0 + 1.95
    lift = (m - 1.45, m - 0.45)
    wall.box(a, (lift[0] - 0.12, lift[1] + 0.12), (z0, z0 + 2.25), (0, 0.04), STONE)
    for u in ((lift[0], m - 0.96), (m - 0.94, lift[1])):
        wall.box(a, u, (z0, z0 + 2.1), (0.04, 0.06), GREY)
    wall.box(a, (lift[1] + 0.2, lift[1] + 0.3), (z0 + 1.0, z0 + 1.25), (0, 0.03), BLACK)
    wall.box(a, (m + 0.35, m + 1.35), (z0, z0 + 2.15), (0, 0.05), WOOD)
    wall.box(a, (m + 1.2, m + 1.26), (z0 + 0.95, z0 + 1.1), (0.05, 0.1), GREY)
    # letterboxes on the brick wall next to the door
    inside = Side('y', side - out * 0.1, -out)
    for i in range(6):
        for k in range(4):
            u, z = d1 + 0.5 + 0.34 * i, z0 + 0.85 + 0.27 * k
            inside.box(a, (u, u + 0.32), (z, z + 0.25), (0, 0.12), GREY)
            inside.box(a, (u + 0.05, u + 0.27), (z + 0.17, z + 0.19), (0.12, 0.125), BLACK)
    a.box((0.45, 0.45, 0.07), (m, 9.6, z1 - 0.035), LIGHT, bevel=0.02)
    if name == 'B':
        # stairs to the cellars and the garage
        x, (s0, s1) = CELLAR, DOWN
        steps(a, x, s0, s1, LOW, DEEP, 13, STONE, down=0.2)
        for y in ((s0 + 0.0, s1),):
            rail(a, (x[0] - 0.05, y[0]), (x[0] - 0.05, y[1]), LOW, LOW + 1.0, GREY, 0.14, bar=0.014)
        rail(a, (x[0] - 0.05, s1 + 0.05), (x1 - 0.1, s1 + 0.05), LOW, LOW + 1.0, GREY, 0.14, bar=0.014)
        a.collide((0.06, s1 - s0, 1.0), (x[0] - 0.05, (s0 + s1) / 2, LOW + 0.5)).collide((x1 - x[0], 0.06, 1.0), ((x1 + x[0]) / 2, s1 + 0.05, LOW + 0.5))
        text(a, 'CANTINE', 0.17, (x1 - 0.108, 6.75, z0 + 2.2), (-1, 0, 0))
        text(a, 'GARAGE', 0.17, (x1 - 0.108, 6.75, z0 + 1.95), (-1, 0, 0))


def lodge(a):
    """The porter's lodge, beside the entrance."""
    x0, x1, y0, y1, z0, z1 = *LODGE, 7.0, 12.0, LOW, CEIL
    span(a, (x0 - 0.1, x0 + 0.1), (y0, y1), (z0, z1), BRICK, solid=True)
    span(a, (x0, x1), (y1 - 0.1, y1 + 0.1), (z0, z1), BRICK, solid=True)
    span(a, (x0, x1), (y0 - 0.1, y0 + 0.1), (z0, z0 + 0.95), BRICK)
    span(a, (x0, x1), (y0 - 0.1, y0 + 0.1), (z1 - 0.5, z1), BRICK)
    a.collide((x1 - x0, 0.2, z1 - z0), ((x0 + x1) / 2, y0, (z0 + z1) / 2))
    for x in (x0, (x0 + x1) / 2, x1):
        span(a, (x - 0.05, x + 0.05), (y0 - 0.05, y0 + 0.05), (z0 + 0.95, z1 - 0.5), WOOD)
    # towards the androne: open door, then a window with its counter
    span(a, (x1 - 0.1, x1 + 0.1), (y0, y0 + 0.3), (z0, z1), BRICK, solid=True)
    span(a, (x1 - 0.1, x1 + 0.1), (y0 + 1.4, y1), (z0, z0 + 1.05), BRICK)
    span(a, (x1 - 0.1, x1 + 0.1), (y0 + 1.4, y0 + 1.7), (z0 + 1.05, z1), BRICK)
    span(a, (x1 - 0.1, x1 + 0.1), (y0 + 3.4, y1), (z0 + 1.05, z1), BRICK)
    span(a, (x1 - 0.1, x1 + 0.1), (y0 + 0.3, y0 + 3.4), (z0 + 2.2, z1), BRICK)
    span(a, (x1 - 0.2, x1 + 0.2), (y0 + 1.6, y0 + 3.5), (z0 + 1.05, z0 + 1.09), WOOD)
    a.collide((0.2, y1 - y0 - 1.4, z1 - z0), (x1, (y0 + 1.4 + y1) / 2, (z0 + z1) / 2))
    a.collide((0.2, 1.1, z1 - z0 - 2.2), (x1, y0 + 0.85, (z0 + 2.2 + z1) / 2))
    text(a, 'PORTINERIA', 0.2, (x1 + 0.108, y0 + 2.5, z0 + 2.5), (1, 0, 0))
    span(a, (x0 + 0.6, x1 - 0.5), (y1 - 1.0, y1 - 0.4), (z0 + 0.72, z0 + 0.76), WOOD, solid=True)
    for x in (x0 + 0.65, x1 - 0.55):
        span(a, (x - 0.04, x + 0.04), (y1 - 0.95, y1 - 0.45), (z0, z0 + 0.72), WOOD)
    a.box((0.45, 0.45, 0.07), ((x0 + x1) / 2, 9.5, z1 - 0.035), LIGHT, bevel=0.02)


def street_side(a):
    """Sidewalk up to the fence, the fence on its stone wall, the steps down, planters behind the wall."""
    span(a, (X0 - 0.6, RAMP[1]), (-5.05, FENCE), (-0.02, 0.05), ASPHALT, solid=True)
    span(a, RAMP, (FENCE, RAMP_Y[0]), (-0.02, 0.05), ASPHALT, solid=True)
    parts = [(X0 - 0.1, DOOR[0]), (DOOR[1], X1)]
    for x in parts:
        span(a, x, (FENCE - 0.05, FENCE + 0.2), (LOW - 0.2, 0.42), STONE, solid=True)
        span(a, (x[0] - 0.03, x[1] + 0.03), (FENCE - 0.09, FENCE + 0.24), (0.42, 0.47), STONE)
        rail(a, (x[0] + 0.05, FENCE + 0.07), (x[1] - 0.05, FENCE + 0.07), 0.5, 1.65, WHITE, 0.17, bar=0.02, posts=2.6, fancy=True)
        a.collide((x[1] - x[0], 0.1, 1.2), ((x[0] + x[1]) / 2, FENCE + 0.07, 1.05))
    # beside no. 5 the fence closes the gap between the two houses
    rail(a, (X0 - 1.15, FENCE + 0.07), (X0 - 0.1, FENCE + 0.07), 0.08, 1.65, WHITE, 0.17, fancy=True)
    span(a, (X0 - 0.1, X0 + 0.1), (FENCE, 0), (LOW - 0.2, 0.3), STONE, solid=True)
    a.collide((1.2, 0.1, 1.7), (X0 - 0.6, FENCE + 0.07, 0.85))
    # entrance: 8 steps down between two walls, open gate at the bottom
    steps(a, DOOR, FENCE - 0.05, -0.25, 0.05, LOW, 8, 'M_Luserna_Stone')
    for x, o in ((DOOR[0], -1), (DOOR[1], 1)):
        span(a, (x, x + o * 0.2), (FENCE + 0.2, 0.0), (LOW - 0.2, 0.42), STONE, solid=True)
        rail(a, (x + o * 0.1, FENCE + 0.25), (x + o * 0.1, -0.05), 0.47, 1.5, WHITE, 0.17, fancy=True, posts=2.3)
        in_ = x - o * 0.1
        a.tube([(in_, FENCE + 0.1, 0.95), (in_, -0.3, -0.35), (in_, 0.05, -0.35)], 0.022, GREY, seg=8)
        # the leaf of the gate, folded back against the side
        rail(a, (x - o * 0.06, 0.05), (x - o * 0.06, 1.6), LOW + 0.06, LOW + 1.55, WHITE, 0.17, fancy=True, posts=1.6)
    # stairlift: rail on two posts and the folded platform
    x = DOOR[1] - 0.22
    a.tube([(x, FENCE + 0.15, 0.55), (x, -0.4, -0.72), (x, 0.0, -0.72)], 0.035, BLACK, seg=8)
    for y, z in ((FENCE + 0.3, 0.45), (-0.45, -0.7)):
        span(a, (x - 0.04, x + 0.04), (y - 0.04, y + 0.04), (z - 0.75, z), BLACK)
    a.box((0.16, 0.62, 0.8), (x - 0.12, FENCE + 0.62, 0.62), GREY, bevel=0.03, seg=2)
    a.collide((0.3, 0.7, 1.4), (x - 0.1, FENCE + 0.62, 0.4))
    # number and bell panel (blank buttons) on the pillars of the androne
    px = DOOR[0] - 0.45
    text(a, '11', 0.42, (px, 3.35 - 0.245, 0.95), (0, -1, 0))
    a.box((0.2, 0.03, 0.42), (px, 3.35 - 0.255, 0.1), GREY, bevel=0.01)
    for i in range(3):
        for k in range(8):
            a.box((0.035, 0.012, 0.022), (px - 0.055 + 0.055 * i, 3.35 - 0.275, -0.06 + 0.045 * k), BLACK)
    # planters
    for x0, x1 in ((X0 + 0.4, -12.0), (-11.0, DOOR[0] - 0.5), (DOOR[1] + 0.5, 13.0), (14.0, X1 - 0.5)):
        span(a, (x0, x1), (FENCE + 1.25, FENCE + 1.4), (LOW, -0.05), STONE)
        for x in (x0, x1 - 0.15):
            span(a, (x, x + 0.15), (FENCE + 0.2, FENCE + 1.25), (LOW, -0.05), STONE)
        face(a, [(x0, FENCE + 0.2, -0.12), (x1, FENCE + 0.2, -0.12), (x1, FENCE + 1.25, -0.12), (x0, FENCE + 1.25, -0.12)], (0, 0, 1), EARTH)
        a.collide((x1 - x0, 1.2, -0.05 - LOW), ((x0 + x1) / 2, FENCE + 0.8, (LOW - 0.05) / 2))


# ---- garden and lawn ----

def garden(a):
    y0 = 18.6
    # ground: slab over the cellar corridor, bare earth under the trees
    span(a, (X0 - 0.2, X1), (y0, LAWN), (LOW - 0.17, LOW - 0.01), EARTH, solid=True)
    path = (0.0, 2.0)
    span(a, path, (y0, 32.6), (LOW - 0.01, LOW + 0.015), ASPHALT)
    span(a, (X0 + 1.5, X1 - 1.2), (22.0, 23.4), (LOW - 0.01, LOW + 0.012), ASPHALT)
    for x in path:
        for y in ((y0, 21.95), (23.45, 32.6)):
            span(a, (x - 0.05, x + 0.05), y, (LOW - 0.01, LOW + 0.07), CONCRETE)
    for x in ((X0 + 1.5, path[0]), (path[1], X1 - 1.2)):
        for y in (21.95, 23.45):
            span(a, x, (y - 0.05, y + 0.05), (LOW - 0.01, LOW + 0.07), CONCRETE)
    # wall between garden and lawn, with the wooden rails of the photo; steps in the middle
    gap = (path[0] - 0.1, path[1] + 0.1)
    for x in ((X0 - 0.2, gap[0]), (gap[1], X1)):
        span(a, x, (LAWN, LAWN + 0.25), (LOW - 0.2, 0.35), CONCRETE, solid=True)
        n = max(1, round((x[1] - x[0]) / 2.4))
        for i in range(n + 1):
            u = x[0] + 0.05 + (x[1] - x[0] - 0.1) * i / n
            span(a, (u - 0.04, u + 0.04), (LAWN + 0.08, LAWN + 0.16), (0.35, 0.95), GREEN)
        for z in (0.55, 0.75, 0.93):
            span(a, x, (LAWN + 0.04, LAWN + 0.08), (z - 0.05, z + 0.05), WOOD)
        a.collide((x[1] - x[0], 0.12, 0.65), ((x[0] + x[1]) / 2, LAWN + 0.12, 0.66))
    steps(a, path, 32.6, LAWN + 0.02, LOW, 0.05, 7, 'M_Luserna_Stone', down=0.2)
    for x in (gap[0], gap[1]):
        span(a, (x - 0.1, x + 0.1), (32.6, LAWN), (LOW - 0.1, 0.35), CONCRETE, solid=True)
    # towards no. 5
    span(a, (X0 - 0.4, X0 - 0.2), (BACK, END), (LOW - 0.2, 0.3), CONCRETE, solid=True)
    fence(a, (X0 - 0.3, BACK + 0.1), (X0 - 0.3, END), 0.3)
    span(a, (X0 - 0.4, X0 + 0.24), (BACK - 0.2, BACK), (LOW - 0.2, FIRST), BRICK, solid=True)
    lamp_posts = [(-0.7, 21.0), (2.7, 29.5), (-18, 24.2), (17, 24.2), (-2.6, 44.0), (-14.5, 57.8)]
    for x, y in lamp_posts:
        z = LOW if y < LAWN else 0.05
        a.cyl(0.035, 0.9, (x, y, z + 0.45), BLACK, seg=8)
        a.lathe([(0.07, 0.9), (0.1, 0.95), (0.1, 1.12)], (x, y, z), LIGHT, seg=12)
        a.lathe([(0.12, 1.12), (0.08, 1.18), (0.0, 1.2)], (x, y, z), BLACK, seg=12)
        a.collide((0.16, 0.16, 1.2), (x, y, z + 0.6))


def fence(a, p, q, z):
    """Green garden fence, 1.4 m."""
    rail(a, p, q, z, z + 1.4, GREEN, 0.14, bar=0.012, posts=2.5)
    along_x = abs(q[0] - p[0]) > abs(q[1] - p[1])
    d = math.dist(p, q)
    a.collide((d, 0.08, 1.4) if along_x else (0.08, d, 1.4), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 0.7))


def lawn(a):
    """The grass on the roof of the garage, its skylights, the white wall, the terrace."""
    x0, x1 = X0 - 0.2, G1 + 0.7
    y0 = LAWN + 0.25
    face(a, [(x0, y0, 0.05), (x1, y0, 0.05), (x1, END, 0.05), (x0, END, 0.05)], (0, 0, 1), GRASS)
    a.collide((x1 - x0, END - y0, 0.05 - ROOF_IN), ((x0 + x1) / 2, (y0 + END) / 2, (0.05 + ROOF_IN) / 2))
    span(a, (0.0 - 0.1, 2.1), (LAWN, y0), (-0.3, 0.05), CONCRETE, solid=True)
    span(a, (x0 - 0.2, x1 + 0.2), (END, END + 0.2), (-0.1, 0.5), CONCRETE, solid=True)
    fence(a, (x0, END + 0.1), (x1, END + 0.1), 0.5)
    span(a, (x1, x1 + 0.2), (LAWN, END), (-0.1, 0.5), CONCRETE, solid=True)
    fence(a, (x1 + 0.1, LAWN + 0.1), (x1 + 0.1, END), 0.5)
    for x, y in DOMES:
        span(a, (x - 0.85, x + 0.85), (y - 0.85, y + 0.85), (0.0, 0.42), CONCRETE, solid=True)
        a.lathe([(0.78, 0.42), (0.74, 0.55), (0.58, 0.70), (0.3, 0.80), (0.0, 0.83)], (x, y, 0), WHITE, seg=20)
    span(a, (3.3, 3.5), (37.8, 59.2), (0.0, 0.5), PLASTER, solid=True)
    span(a, (3.26, 3.54), (37.76, 59.24), (0.5, 0.56), STONE)
    # the terrace: a U open towards the building
    ring = [(-2.2, 40.3), (-2.2, 56.1), (-27.1, 56.1), (-27.1, 38.9), (-18.6, 37.0), (-17.4, 48.1), (-11.7, 48.1), (-12.2, 39.0), (-4.4, 38.2)]
    b = nt.bmesh.new()
    b.faces.new([b.verts.new((*p, 0.075)) for p in ring])
    b.normal_update()
    if next(iter(b.faces)).normal.z < 0:
        nt.bmesh.ops.reverse_faces(b, faces=b.faces)
    nt.bmesh.ops.triangulate(b, faces=b.faces)
    a._add(b, 'M_Paving_Blocks', None, smooth=False)
    for p, q in zip(ring, ring[1:] + ring[:1]):
        d = math.dist(p, q)
        a.box((d + 0.16, 0.16, 0.12), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0.06), STONE, rot=(0, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))))


# ---- ramp and garage ----

def ramp(a):
    (x0, x1), (y0, y1) = RAMP, RAMP_Y
    top = 0.05
    face(a, [(x0, y0, top), (x1, y0, top), (x1, y1, DEEP), (x0, y1, DEEP)], (0, 0, 1), CONCRETE)
    a.collide_hull([(x, y, z) for x in (x0 - 0.05, x1 + 0.05) for y, z in ((y0, top), (y1, DEEP), (y0, DEEP - 0.3), (y1, DEEP - 0.3))])
    slope = (top - DEEP) / (y1 - y0)
    for i in range(1, 68):  # grooves across the ramp, so the wheels grip
        y = y0 + 0.4 * i
        if y < y1:
            z = top - slope * (y - y0) + 0.004
            face(a, [(x0 + 0.5, y, z), (x1 - 0.5, y, z), (x1 - 0.5, y + 0.06, z - slope * 0.06), (x0 + 0.5, y + 0.06, z - slope * 0.06)], (0, 0, 1), ASPHALT)
    span(a, RAMP, (y1, LAWN + 0.3), (DEEP - 0.2, DEEP), CONCRETE, solid=True)
    # outer wall: as tall as the street beside no. 21, a parapet behind it
    span(a, (x1, x1 + 0.22), (y0 + 0.1, 12.6), (DEEP - 0.2, 0.12), CONCRETE, solid=True)
    span(a, (x1, x1 + 0.22), (12.6, LAWN), (DEEP - 0.2, 0.95), CONCRETE, solid=True)
    span(a, (X1, x0), (BACK, LAWN), (DEEP - 0.2, -0.25), CONCRETE, solid=True)
    rail(a, (X1 + 0.1, BACK + 0.1), (X1 + 0.1, LAWN), -0.25, 0.5, GREEN, 0.14, bar=0.012, posts=2.5)
    a.collide((0.1, LAWN - BACK, 0.75), (X1 + 0.1, (LAWN + BACK) / 2, 0.125))
    # gate, open: two leaves against the walls
    for x, o in ((x0, 1), (x1, -1)):
        span(a, (x - 0.1 * o, x + 0.06 * o), (y0 - 0.18, y0), (0.0, 1.9), WHITE, solid=True)
        rail(a, (x + o * 0.05, y0 + 0.05), (x + o * 0.05, y0 + 1.7), 0.12, 1.7, WHITE, 0.17)
    # drain at the bottom, mouth of the garage
    span(a, (x0 + 0.1, x1 - 0.1), (y1 + 0.2, y1 + 0.42), (DEEP, DEEP + 0.006), BLACK)
    y = LAWN
    span(a, (x0, x1), (y, y + 0.3), (DEEP + 2.6, 0.95), CONCRETE, solid=True)
    text(a, 'GARAGE', 0.42, ((x0 + x1) / 2, y - 0.01, DEEP + 3.05), (0, -1, 0), 'M_Road_Paint_Blue')
    for x in (x0 + 0.03, x1 - 0.03):
        span(a, (x - 0.03, x + 0.03), (y - 0.02, y + 0.3), (DEEP, DEEP + 2.6), GREY)
    span(a, (x0 + 0.06, x1 - 0.06), (y + 0.3, y + 1.9), (DEEP + 2.63, DEEP + 2.7), GREY)  # the door, tilted up


BOX = 3.0
ROWS = [(LAWN + 0.3, 40.7, 1, [31 - BOX * k for k in range(8)]), (47.3, GY, -1, [31 - BOX * k for k in range(9)])]
OPEN = {(0, 1), (0, 4), (1, 2), (1, 5), (1, 6)}


def garage(a):
    y0, y1, z0, z1 = LAWN + 0.3, GY, DEEP, ROOF_IN
    span(a, (G0 - 0.2, G1 + 0.2), (y0, y1 + 0.2), (z0 - 0.2, z0), CONCRETE, solid=True)
    face(a, [(G0, y0 - 0.05, z1), (G1, y0 - 0.05, z1), (G1, y1, z1), (G0, y1, z1)], (0, 0, -1), PLASTER)
    # outer walls: towards the garden with the mouth of the ramp and the corridor of the cellars
    for x in ((G0 - 0.2, CELLAR[0]), (CELLAR[1], RAMP[0]), (RAMP[1], G1 + 0.2)):
        span(a, x, (LAWN, y0), (z0 - 0.2, z1), PLASTER, solid=True)
    span(a, (G0 - 0.2, G1 + 0.2), (y1, y1 + 0.2), (z0 - 0.2, z1), PLASTER, solid=True)
    for x in ((G0 - 0.2, G0), (G1, G1 + 0.2)):
        span(a, x, (y0, y1), (z0 - 0.2, z1), PLASTER, solid=True)
    for p, q, n in (((G0, y1 - 0.01), (G1, y1 - 0.01), (0, -1, 0)), ((G1 - 0.01, y0), (G1 - 0.01, y1), (-1, 0, 0)), ((G0 + 0.01, 40.7), (G0 + 0.01, 47.3), (1, 0, 0))):
        face(a, [(*p, z0 + 0.9), (*q, z0 + 0.9), (*q, z0 + 1.05), (*p, z0 + 1.05)], n, 'M_Road_Paint_Blue')
    # boxes: partitions, beam over the doors, tilting doors with their number
    number = 1
    for r, (b0, b1, out, edges) in enumerate(ROWS):
        mouth = b1 if out > 0 else b0
        for x in edges:
            span(a, (x - 0.08, x + 0.08), (b0, b1), (z0, z1), PLASTER, solid=True)
        span(a, (edges[-1], edges[0]), (mouth - 0.1, mouth + 0.1), (z0 + 2.2, z1), PLASTER)
        a.collide((edges[0] - edges[-1], 0.2, z1 - z0 - 2.2), ((edges[0] + edges[-1]) / 2, mouth, (z0 + 2.2 + z1) / 2))
        for i, x in enumerate(edges[:-1]):
            u = (x - BOX + 0.1, x - 0.1)
            mid = (u[0] + u[1]) / 2
            if (r, i) in OPEN:
                span(a, u, (mouth - out * 0.2, mouth - out * 2.2), (z0 + 2.24, z0 + 2.29), GREY)
            else:
                span(a, u, (mouth - out * 0.04, mouth + out * 0.0), (z0, z0 + 2.2), GREY)
                for k in range(1, 14):
                    span(a, u, (mouth, mouth + out * 0.012), (z0 + 0.157 * k - 0.02, z0 + 0.157 * k + 0.02), GREY)
                span(a, (mid - 0.08, mid + 0.08), (mouth, mouth + out * 0.05), (z0 + 0.95, z0 + 1.0), BLACK)
                a.collide((u[1] - u[0], 0.1, 2.2), (mid, mouth, z0 + 1.1))
            text(a, str(number), 0.28, (mid, mouth + out * 0.105, z0 + 2.55), (0, out, 0))
            number += 1
    # the rest of the first row, beside the corridor, is solid
    span(a, (G0, CELLAR[0]), (y0, 40.7), (z0, z1), PLASTER, solid=True)
    span(a, (CELLAR[1], ROWS[0][3][-1] - 0.08), (y0, 40.7), (z0, z1), PLASTER, solid=True)
    span(a, CELLAR, (y0, 40.7), (z0 + 2.15, z1), PLASTER, solid=True)
    text(a, 'SCALA B - CANTINE', 0.2, ((CELLAR[0] + CELLAR[1]) / 2, 40.71, z0 + 2.5), (0, 1, 0))
    # beams and lamps along the aisles, arrows on the floor
    for x in (28, 22, 16, 10):
        span(a, (x - 0.15, x + 0.15), (40.8, 47.2), (z1 - 0.3, z1), CONCRETE)
    for x in (30.0, 25, 19, 13, 7.6):
        a.box((1.3, 0.16, 0.07), (x, 44.0, z1 - 0.035), LIGHT)
    for y in (38.0, 50.5):
        a.box((0.16, 1.3, 0.07), (34.4, y, z1 - 0.035), LIGHT)
    for x in (24.0, 14.0):
        for s, y in ((1, 45.6), (-1, 42.4)):
            pts = [(x - 0.9 * s, y - 0.07), (x + 0.2 * s, y - 0.07), (x + 0.2 * s, y + 0.07), (x - 0.9 * s, y + 0.07)]
            face(a, [(*p, z0 + 0.006) for p in pts], (0, 0, 1), LINE)
            face(a, [(x + 0.2 * s, y - 0.25, z0 + 0.006), (x + 0.9 * s, y, z0 + 0.006), (x + 0.2 * s, y + 0.25, z0 + 0.006)], (0, 0, 1), LINE)


def cellars(a):
    """Corridor from the stairs of staircase B to the garage, under the garden."""
    (x0, x1), y0, y1 = CELLAR, DOWN[1], LAWN
    z0, z1 = DEEP, LOW - 0.17
    span(a, (x0 - 0.2, x1 + 0.2), (y0, y1 + 0.32), (z0 - 0.2, z0), CONCRETE, solid=True)
    face(a, [(x0, y0, z1 - 0.01), (x1, y0, z1 - 0.01), (x1, y1 + 0.3, z1 - 0.01), (x0, y1 + 0.3, z1 - 0.01)], (0, 0, -1), PLASTER)
    for x in ((x0 - 0.2, x0), (x1, x1 + 0.2)):
        span(a, x, (DOWN[0] - 0.2, y1), (z0 - 0.2, LOW - 0.17), PLASTER, solid=True)
    span(a, (x0 - 0.2, x1 + 0.2), (DOWN[0] - 0.2, DOWN[0]), (z0 - 0.2, LOW - 0.17), PLASTER, solid=True)
    for i in range(9):
        y = y0 + 1.6 + 2.5 * i
        for x, o in ((x0, 1), (x1, -1)):
            Side('y', x, o).box(a, (y, y + 0.85), (z0, z0 + 1.95), (0, 0.03), WOOD)
            Side('y', x, o).box(a, (y + 0.72, y + 0.76), (z0 + 0.95, z0 + 1.05), (0.03, 0.07), GREY)
        if i % 2 == 0:
            a.box((0.16, 0.9, 0.06), ((x0 + x1) / 2, y + 1.6, z1 - 0.04), LIGHT)


# ---- the cedar ----

def cedar():
    """SM_Tree_Cedrus_A: tall trunk, wide flat layers of branches that droop at the tips."""
    rnd = random.Random(23)
    a = Asset('SM_Tree_Cedrus_A', 'Trees', 20000)
    height = 17.0
    bark = 'M_Bark_Tilia'
    axis = [Vector((rnd.gauss(0, 0.07) * k * 0.4, rnd.gauss(0, 0.07) * k * 0.4, height * k / 8)) for k in range(9)]
    axis[0] = Vector((0, 0, -0.2))
    radii = [0.42] + [0.33 * (1 - 0.92 * k / 8) for k in range(1, 9)]
    a.tube([tuple(p) for p in axis], radii, bark, seg=12)
    a.crown = ((0, 0, -4.0), (6.5, 6.5, 14.0))  # low: every spray is lit from above

    def spray(p, d, size, droop):
        """Card lying along direction d, tip a little down, folded along its middle."""
        d = Vector((d.x, d.y, 0)).normalized()
        side = Vector((-d.y, d.x, 0))
        tip = d * size + Vector((0, 0, -droop * size))
        fold = Vector((0, 0, -0.16 * size + rnd.uniform(-0.1, 0.1) * size))
        base = p - d * size * 0.25
        l0, l1 = base - side * size / 2 + fold, base - side * size / 2 + tip + fold
        r0, r1 = base + side * size / 2 + fold, base + side * size / 2 + tip + fold
        a.quad([tuple(l1), tuple(base + tip), tuple(base), tuple(l0)], 'M_Leaves_Cedrus', uvs=[(0, 1), (0.5, 1), (0.5, 0), (0, 0)])
        a.quad([tuple(base + tip), tuple(r1), tuple(r0), tuple(base)], 'M_Leaves_Cedrus', uvs=[(0.5, 1), (1, 1), (1, 0), (0.5, 0)])
    levels = 34
    for i in range(levels):
        t = (i + 0.5) / levels
        z = 2.7 + (height - 3.2) * t
        k = min(7, int(z / height * 8))
        p = axis[k].lerp(axis[k + 1], z / height * 8 - k)
        ang = i * 2.399 + rnd.uniform(-0.35, 0.35)
        reach = (5.6 * (1 - t) ** 0.75 + 0.7) * rnd.uniform(0.78, 1.08)
        d = Vector((math.cos(ang), math.sin(ang), 0))
        rise = 0.10 + 0.35 * t
        pts = [p + d * reach * u + Vector((0, 0, reach * (rise * u - 0.42 * u * u))) for u in (0, 0.25, 0.5, 0.75, 1.0)]
        r = 0.05 + 0.07 * (1 - t)
        a.tube([tuple(q) for q in pts], [r * (1 - 0.8 * u / 4) for u in range(5)], bark, seg=6)
        n = int(reach * 9)
        for j in range(n):
            u = 0.22 + 0.78 * (j + rnd.random()) / n
            s = min(3, int(u * 4))
            q = pts[s].lerp(pts[s + 1], u * 4 - s)
            swing = rnd.choice((-1, 1)) * rnd.uniform(0.35, 1.25) * (1.15 - 0.55 * u)
            e = Vector((math.cos(ang + swing), math.sin(ang + swing), 0))
            out = reach * 0.30 * rnd.random() * (1.2 - u)
            spray(q + e * out + Vector((0, 0, rnd.uniform(-0.10, 0.16))), e, rnd.uniform(0.95, 1.6), rnd.uniform(0.12, 0.42))
        spray(pts[-1], d, 1.3, 0.45)
    for j in range(26):  # the top
        ang = j * 2.399
        spray(axis[8] - Vector((0, 0, 0.09 * j)), Vector((math.cos(ang), math.sin(ang), 0)), 0.55 + 0.028 * j, 0.5)
    return a.collide((0.7, 0.7, 5.0), (0, 0, 2.5))


# ---- what stands in it ----

def props():
    out = {}

    def put(name, x, y, look, scale=1.0, up=0.0):
        e, s = world(x, y)
        out.setdefault(name, []).append([round(e, 2), round(s, 2), heading(*look), round(scale, 2), round(up, 3)])
    rnd = random.Random(1970)
    low = LOW - 0.05 - 0.01  # StreetScene puts things 5 cm above the street, cars 6.5 cm
    for x, y, k in CEDARS:
        t = rnd.uniform(0, 6.283)
        put('SM_Tree_Cedrus_A', x, y, (math.cos(t), math.sin(t)), k, low)
    bushes = [(-1.4, 20.4), (3.4, 20.6), (-1.6, 25.2), (3.7, 25.4), (3.6, 28.1), (-1.5, 31.4), (14.6, 20.2), (17.0, 20.4), (-15.4, 20.3),
              (-24.2, 20.6), (-21.0, 33.4), (-19.0, 33.6), (17.6, 33.5), (19.8, 33.4), (27.6, 25.6), (28.6, 33.4), (-30.6, 25.4), (-4.8, 33.7)]
    for x, y in bushes:
        t = rnd.uniform(-0.5, 0.5)
        put('SM_Hedge_Park', x, y, (math.sin(t), -math.cos(t)), rnd.uniform(0.55, 0.8), low)
    for x0, x1 in ((X0 + 0.4, -12.0), (-11.0, DOOR[0] - 0.5), (DOOR[1] + 0.5, 13.0), (14.0, X1 - 0.5)):
        n = int((x1 - x0) / 1.9)
        for i in range(n):
            if rnd.random() < 0.75:
                put('SM_Hedge_Park', x0 + (x1 - x0) * (i + 0.5) / n, FENCE + 0.72, (0, -1), rnd.uniform(0.42, 0.52), -0.17)
    for x, y, look, z in ((-12.0, 21.4, (0, 1), LOW), (12.4, 24.1, (0, -1), LOW), (24.0, 24.1, (0, -1), LOW), (-8.0, 55.2, (0, -1), 0.075), (-20.0, 55.2, (0, -1), 0.075),
                          (-26.2, 46.0, (1, 0), 0.075)):
        put('SM_Bench_Turin', x, y, look, 1.0, z - 0.05)
    put('SM_Bin_Street', 2.7, 21.2, (-1, 0), 1.0, LOW - 0.05)
    for name, x, y, look in (('SM_Car_Hatchback|Paint_Silver', 26.5, 37.9, (0, 1)), ('SM_Car_City_Tall|Paint_Red', 17.5, 38.0, (0, 1)),
                             ('SM_Car_SUV|Paint_Black', 23.5, 50.0, (0, -1)), ('SM_Car_Hatchback|Paint_Blue', 14.5, 50.0, (0, -1)),
                             ('SM_Car_City_Tall|Paint_White', 35.7, 49.9, (0, -1))):
        put(name, x, y, look, 1.0, DEEP - 0.065)
    return out


def lights():
    """[east, south, height, candelas, reach]: the lamps of the covered places."""
    spots = [(25, 44, -1.0, 14, 11), (13, 44, -1.0, 14, 11), (34.4, 41, -1.0, 12, 10), (34.4, 50, -1.0, 9, 8), (8, 44, -1.0, 8, 8),
             (8, 15.5, -1.8, 5, 6), (8, 23, -1.8, 5, 6), (8, 31, -1.8, 5, 6), (8, 38, -1.8, 4, 5),
             (5, 9.6, 1.4, 7, 7), (21, 9.6, 1.4, 6, 7), (-22, 9.6, 1.4, 6, 7), (-3.8, 9.5, 1.4, 5, 5),
             (1, 6, 1.4, 6, 8), (1, 13.6, 1.4, 6, 8), (-12, 9, 1.4, 6, 9), (13.5, 9, 1.4, 6, 9), (28, 9, 1.4, 6, 9), (-29, 9, 1.4, 6, 9)]
    out = []
    for x, y, z, cd, r in spots:
        e, s = world(x, y)
        out.append([round(e, 2), round(s, 2), z, cd, r])
    return out


def house():
    a = Asset(NAME, 'Landmarks', 190000)
    for part in (building, ground_floor, street_side, garden, lawn, ramp, garage, cellars):
        before = sum(len(f.verts) - 2 for f in a.bm.faces)
        part(a)
        print('   {:14s} {:6d} tris'.format(part.__name__, sum(len(f.verts) - 2 for f in a.bm.faces) - before))
    # the photo's bricks are thin: the texture at 60% of its size
    brick = a.slot(BRICK)
    for f in a.bm.faces:
        if f.material_index == brick:
            for loop in f.loops:
                loop[a.uv].uv *= 1.65
    return a


# ways that must stay open
ROUTES = {  # name: half width, height, height of the start, points
    'street, androne, garden, lawn': (0.36, 1.8, 0.05, [(1, -4), (1, 10), (1, 30), (1, 38), (-8, 40), (-7, 50)]),
    'garden paths': (0.36, 1.8, LOW, [(1, 17), (1, 22.7), (30, 22.7), (1, 22.7), (-30, 22.7)]),
    'open ground floor': (0.36, 1.8, LOW, [(1, 1.5), (10.6, 1.5), (10.6, 14.6), (26, 14.6), (26, 2.2)]),
    'open ground floor, other half': (0.36, 1.8, LOW, [(1, 1.5), (-14.7, 1.5), (-14.7, 14.6), (-30, 14.6), (-30, 2.2)]),
    'staircase A': (0.36, 1.8, LOW, [(-14.7, 14.6), (-18.2, 14.6), (-18.2, 7.1), (-20.5, 7.1), (-22, 10)]),
    'staircase C': (0.36, 1.8, LOW, [(10.6, 14.6), (17.2, 14.6), (17.2, 7.1), (20, 7.1), (21, 10)]),
    'porter': (0.36, 1.8, LOW, [(1, 7.85), (-3.8, 7.85), (-3.8, 10)]),
    'staircase B, cellars, garage': (0.36, 1.8, LOW, [(1, 7.1), (3.8, 7.0), (8.0, 6.85), (8, 11), (8, 38), (8, 44), (30, 44), (34.6, 44), (34.6, 20), (34.6, -4)]),
    'car: street, ramp, aisle': (1.05, 1.9, 0.05, [(34.6, -5), (34.6, 41.5), (32, 44), (9, 44)]),
    'car: end stall': (1.05, 1.9, DEEP, [(34.6, 37), (34.6, 45.5)]),
    'car: open box 2': (1.05, 1.9, DEEP, [(26.5, 44), (26.5, 40), (26.5, 37.8)]),
}


def check_routes(a):
    """Walks and drives every way of ROUTES through the UCX_ shapes: a floor without holes or high steps, room around."""
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for i, o in enumerate(a._objects(False)):
        me, n = o.data, len(verts)
        if i:
            verts += [v.co.copy() for v in me.vertices]
            faces += [[n + k for k in f.vertices] for f in me.polygons]
        bpy.data.objects.remove(o)  # or the exported mesh would be called SM_....001
        bpy.data.meshes.remove(me)
    tree = BVHTree.FromPolygons(verts, faces)
    down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
    for name, (half, tall, z, points) in ROUTES.items():
        for p, q in zip(points, points[1:]):
            n = max(1, int(math.dist(p, q) / 0.1))
            along = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized()
            for i in range(n + 1):
                at = Vector((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, z + 0.45))
                hit = tree.ray_cast(at, down, 0.9)[0]
                floor = hit.z if hit else 0.0 if at.y < FENCE or at.y > LAWN else None  # the city's own ground
                assert floor is not None and abs(floor - z) < 0.2, '{}: no floor at {}'.format(name, tuple(at))
                z = floor
                over = tree.ray_cast(Vector((at.x, at.y, z + 0.3)), up, tall - 0.3)[0]
                assert over is None, '{}: only {:.2f} m high at {}'.format(name, over.z - z, tuple(at))
                for h in (0.5, 1.0, tall - 0.1):
                    for side in (Vector((-along.y, along.x, 0)), Vector((along.y, -along.x, 0)), along):
                        reach = half if side is not along else 0.36
                        wall = tree.ray_cast(Vector((at.x, at.y, z + h)), side, reach)
                        assert wall[0] is None, '{}: {:.2f} m from a wall at {}, height {}'.format(name, wall[3], tuple(at), h)
        print('   way open: ' + name)


def ring(*points):
    return [[round(v, 2) for v in world(*p)] for p in points]


def placement():
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    hole = ring((X0 - 0.15, FENCE + 0.05), (X1 + 0.1, FENCE + 0.05), (X1 + 0.1, RAMP_Y[0] + 0.1), (RAMP[1] + 0.1, RAMP_Y[0] + 0.1),
                (RAMP[1] + 0.1, LAWN + 0.12), (X0 - 0.3, LAWN + 0.12), (X0 - 0.3, BACK - 0.1), (X0 + 0.1, BACK - 0.1), (X0 + 0.1, 0), (X0 - 0.05, 0))
    old['landmarks'][NAME] = dict(at=list(C), front=[round(v, 4) for v in FRONT], hides='San_Marino_11', replaces=list(ring((0, 10))[0]), opening=hole)
    clear = [[*ring((x, y))[0], r] for x, y, r in ((34.6, -7.5, 3.2), (34.6, -10.0, 3.2), (1.0, -7.5, 1.2))]
    old['props'][NAME] = dict(instead=ring((X0, 0), (RAMP[1], 0), (RAMP[1], END), (X0, END)), keepClear=clear, lights=lights(), instances=props())
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Street': ((3, 3, 11), (-12, -34, 3), 24),
    'Entrance': ((1.2, 4, 0.2), (-0.6, -7.2, 1.7), 26),
    'Androne': ((1.4, 16, -0.2), (0.6, 0.6, 0.45), 20),
    'Garden': ((8, 16, 6), (-16, 52, 9), 24),
    'Ramp': ((34.6, 24, -2.2), (34.3, -8.5, 2.6), 28),
    'Garage': ((14, 43, -2.6), (35.2, 45.6, -1.6), 20),
    'Cellars': ((8.0, 30, -2.5), (8.0, 11.6, -1.9), 22),
    'Above': ((0, 26, 0), (-46, -22, 62), 30),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []  # views to draw; `none`: only the files
    nt.reset()
    a, t = house(), cedar()
    check_routes(a)
    if not args or 'none' in args:  # with a list of views nothing is written but the pictures
        for o in (a, t):
            o.export()
        placement()
    a.place()
    for x, y, _k in CEDARS:
        t.place((x, y, LOW))
    if not args or 'none' in args:
        nt.save('Via_San_Marino_11')
        nt.write_qa('A7_Via_San_Marino_11', [a, t])
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, 150), ground=False)
    for e, s, z, cd, _r in lights():  # the lamps, as the game has them
        light = bpy.data.lights.new('Lamp', 'POINT')
        light.energy, light.shadow_soft_size = cd * 8, 0.2
        o = bpy.data.objects.new('Lamp', light)
        d = (e - C[0], s - C[1])
        o.location = (d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1]), z - 0.15)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not args or name in args:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_San_Marino_11_{}.jpg'.format(name), (1200, 800), 20)


if __name__ == '__main__':
    main()
