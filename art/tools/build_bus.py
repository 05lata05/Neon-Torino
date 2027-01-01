"""The GTT city bus with its inside (A6): 12 m, low floor, three double doors on its right side.

    blender --background --python art/tools/build_bus.py            (`-- none`: only the files; `-- draft`: small pictures; `-- Door`: only that one)

    SM_GTT_Bus        parked bus: wheels, shut doors, dark panes, nothing inside
    SM_GTT_Bus_Body   the bus that drives: no wheels, three open doorways, window holes, the inside
    SM_GTT_Bus_Glass  its see-through panes, same pivot: apart because Nanite draws no see-through material
    SM_GTT_Bus_Leaf   one leaf of a door, 0.62 x 2.06 m. Pivot: bottom of the hinge edge, middle of the thickness. In Unreal it goes from
                      the pivot towards +X with its outside at +Y; the leaf on the front side of a door is the same one mirrored (scale X -1)

Photos of GTT buses were not found: the livery is the tram's (yellow lower side, blue roof and front). Invented details: every
shape and measure, and the whole inside (number and places of the seats, colours, poles, cabin, dashboard, ticket machines); it
only follows what low-floor city buses have in common: seats on the wheel boxes, room for a wheelchair at the middle door, engine in
the left rear corner. No brands, logos, arms of the city or readable plates.

Here everything is written as (f, r, z): forward of the pivot, to the bus's right, up. Unreal: the same, in centimetres.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import nt_art as nt  # noqa: E402
from build_vehicles import wheel  # noqa: E402
from nt_art import Asset  # noqa: E402

DARK, TYRE, BLACK, GREY = 'M_Glass_Dark', 'M_Rubber_Black', 'M_Metal_Black', 'M_Metal_Grey'
WHITE, RED, DISPLAY = 'M_Light_White', 'M_Light_Red', 'M_Display'
YELLOW, BLUE, PAINT = 'M_GTT_Yellow', 'M_GTT_Blue', 'M_Paint_White'
PANEL, TRIM, FLOOR = 'M_Seat_Grey', 'M_Panel_Dark', 'M_Floor_Laminate'  # inside: walls, dark plastic, floor
CLEAR = 'M_Shop_Glass'  # the panes of the shops (M_CityPane in Unreal): no texture set of its own

L, W, H = 12.0, 2.55, 3.05
HW = W / 2
PROFILE = [(0.32, HW - 0.06), (0.50, HW), (1.15, HW), (2.55, HW - 0.03), (2.78, HW - 0.09), (2.96, HW - 0.28), (3.02, HW - 0.6), (H, 0.0)]
RADIUS, AXLES, TRACK = 0.48, (-3.05, 2.95), HW - 0.17
END, F0, F1 = 0.35, -L / 2 + 0.35, L / 2 - 0.35
DOORS, DOOR, SILL, HEAD = (4.55, -0.05, -4.55), 0.62, 0.36, 2.42  # middle of the doorways, half their width, floor, top
HINGE = 1.214  # r of the leaves when shut
WALL = 1.19  # the inside face of the sides
WAIST, TOP = 1.15, 2.55  # of the windows
CABIN = 0.66  # floor of the driver
EYE = (4.44, -0.74, 1.90)


def clear_glass():
    """The see-through slot: only a name for Unreal, here a pane that lets the light through."""
    nt.MATERIALS.setdefault('Shop_Glass', {'tile_metres': 1.0})
    if CLEAR in bpy.data.materials:
        return
    m = bpy.data.materials.new(CLEAR)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, mix = t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeMixShader')
    see, shine, edge = t.nodes.new('ShaderNodeBsdfTransparent'), t.nodes.new('ShaderNodeBsdfGlossy'), t.nodes.new('ShaderNodeFresnel')
    see.inputs['Color'].default_value = (0.80, 0.86, 0.85, 1)
    shine.inputs['Roughness'].default_value = 0.04
    back, ior = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeMapRange')  # the same from behind: a pane is one face
    ior.inputs['To Min'].default_value, ior.inputs['To Max'].default_value = 1.35, 1 / 1.35
    t.links.new(back.outputs['Backfacing'], ior.inputs['Value'])
    t.links.new(ior.outputs['Result'], edge.inputs['IOR'])
    t.links.new(edge.outputs[0], mix.inputs[0])
    t.links.new(see.outputs[0], mix.inputs[1])
    t.links.new(shine.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs['Surface'])


def put(f, r, z):
    return (-r, -f, z)


def half(z):
    for (z0, w0), (z1, w1) in zip(PROFILE, PROFILE[1:]):
        if z <= z1:
            return w0 + (w1 - w0) * max(0, z - z0) / (z1 - z0)
    return 0


def face(a, points, mat, look, **kw):
    """A flat face through (f, r, z) points that looks towards `look`, also in (f, r, z)."""
    pts = [Vector(put(*p)) for p in points]
    n = Vector((0, 0, 0))
    for i, p in enumerate(pts):
        n += p.cross(pts[(i + 1) % len(pts)])
    a.quad([tuple(p) for p in (pts if n.dot(Vector(put(*look))) > 0 else pts[::-1])], mat, **kw)


def box(a, f, r, z, mat, **kw):
    """A box given by its three spans."""
    a.box((abs(r[1] - r[0]), abs(f[1] - f[0]), abs(z[1] - z[0])), put(sum(f) / 2, sum(r) / 2, sum(z) / 2), mat, **kw)


def pole(a, points, radius=0.017, mat=YELLOW, seg=8):
    a.tube([put(*p) for p in points], radius, mat, seg=seg)


def side(a, s, f0, f1, z0, z1, mat, out=0.0, step=1.0):
    """A piece of the side that follows the profile; s = 1: the bus's right."""
    zs = [z0] + [z for z, _ in PROFILE if z0 + 1e-6 < z < z1 - 1e-6] + [z1]
    n = max(1, round((f1 - f0) / step))
    a.grid([[put(f0 + (f1 - f0) * i / n, s * (half(z) + out), z) for i in range(n + 1)] for z in zs], mat, flip=s < 0)


def spans(s):
    """The side cut at the wheel arches and the doorways: [(f0, f1, kind)]."""
    cuts = [(x - RADIUS - 0.10, x + RADIUS + 0.10, 'arch') for x in AXLES] + ([(d - DOOR, d + DOOR, 'door') for d in DOORS] if s > 0 else [])
    marks = sorted({F0, F1, *[c for q in cuts for c in q[:2]]})
    return [(p, q, next((k for x, y, k in cuts if x < (p + q) / 2 < y), '')) for p, q in zip(marks, marks[1:])]


def joints(s):
    """Where a pane of the side ends."""
    return [f for f in (F0 + (F1 - F0) * k / 8 for k in range(1, 8)) if s < 0 or all(abs(f - d) > 0.7 for d in DOORS)]


def end_point(g, t, z, inset=0.0):
    """A point of the rounded front (g = 1) or back (g = -1); t goes from the bus's left (0) to its right (pi)."""
    n = 2.8
    c, q = math.cos(t), math.sin(t)
    lean = (0.10 if g > 0 else 0.04) * max(0, z - WAIST) / 1.9
    f = F1 + (END - lean - inset) * abs(q) ** (2 / n)
    return (g * f, -math.copysign(abs(c) ** (2 / n), c) * max(0, half(z) - inset), z)


COLS = [math.pi * k / 28 for k in range(29)]
ROWS = [0.32, 0.50, 0.72, 0.95, WAIST] + [WAIST + 1.4 * k / 7 for k in range(1, 8)] + [2.66, 2.78, 2.90, 2.96, 3.0, 3.02, H]


def end_paint(g, k, i):
    """Material of a cell of the front or back; None: a pane."""
    z, e = (ROWS[i] + ROWS[i + 1]) / 2, min(COLS[k], math.pi - COLS[k + 1])
    if g > 0:
        if WAIST < z < 2.78 and e > 0.30:
            return None if z < TOP else DARK
        return BLACK if 0.72 < z < WAIST and e > 0.45 else BLUE if z > WAIST or e > 0.22 else YELLOW
    return None if 1.5 < z < TOP and e > 0.40 else BLUE if z > WAIST else YELLOW


def shell(a, glass, pane, inside):
    """The outside. Panes go to `glass` with the material `pane`; inside: the skin is seen from within as well."""
    for s in (-1, 1):
        for p, q, kind in spans(s):
            if kind == 'door':
                side(a, s, p, q, HEAD, TOP, BLACK)
                face(a, [(p, 1.10, HEAD), (q, 1.10, HEAD), (q, half(HEAD), HEAD), (p, half(HEAD), HEAD)], BLACK, (0, 0, -1))
                box(a, (p, q), (1.15, 1.264), (0.29, SILL - 0.002), BLACK)
                box(a, (p + 0.01, q - 0.01), (1.20, 1.268), (SILL - 0.02, SILL + 0.004), YELLOW)
                for e, d in ((p, 1), (q, -1)):  # jambs: from the skin to the edge of the leaf, then a post that leaves it room to turn
                    zs = [0.32, 0.50, WAIST, HEAD]
                    for back in (False, True):  # seen from the doorway and through the pane beside it
                        a.grid([[put(e, half(z), z), put(e, 1.234, z)] for z in zs], BLACK, smooth=False, flip=back)
                    box(a, (e - d * 0.026, e - d * 0.075), (1.165, 1.235), (0.32, HEAD + 0.02), BLACK)
                    face(a, [(e, 1.234, 0.32), (e - d * 0.03, 1.234, 0.32), (e - d * 0.03, 1.234, HEAD), (e, 1.234, HEAD)], BLACK, (0, -1, 0), both=True)
                continue
            if kind == 'arch':
                c, n, rr = (p + q) / 2, 24, RADIUS + 0.09
                arc = [(c + rr * math.cos(math.pi * k / n), 0.48 + rr * math.sin(math.pi * k / n)) for k in range(n + 1)]
                arc = [(q, 0.48)] + arc + [(p, 0.48)]
                for (fa, za), (fb, zb) in zip(arc, arc[1:]):  # the panel above the arch and the lining of the wheel box
                    face(a, [(fa, s * HW, za), (fb, s * HW, zb), (fb, s * HW, WAIST), (fa, s * HW, WAIST)], YELLOW, (0, s, 0))
                    face(a, [(fa, s * HW, za), (fb, s * HW, zb), (fb, s * (HW - 0.45), zb), (fa, s * (HW - 0.45), za)], BLACK, (c - (fa + fb) / 2, 0, 0.48 - (za + zb) / 2 - 1e-3))
                for e in (p, q):
                    face(a, [(e, s * half(0.32), 0.32), (e, s * HW, 0.50), (e, s * (HW - 0.45), 0.50), (e, s * (HW - 0.45), 0.32)], BLACK, (c - e, 0, 0))
                box(a, (p, q), (s * (HW - 0.46), s * (HW - 0.44)), (0.20, 1.06), BLACK)
            else:
                side(a, s, p, q, 0.32, WAIST, YELLOW)
            side(glass, s, p, q, WAIST, 2.44 if inside else TOP, pane)
            if inside:
                side(a, s, p, q, 2.44, TOP, DARK)  # behind it runs the edge of the ceiling
        for f in joints(s):
            side(a, s, f - 0.012, f + 0.012, WAIST, TOP, TYRE, 0.004)
        for p, q, kind in spans(s):
            if kind != 'door':
                side(a, s, p, q, 2.12, 2.135, TYRE, 0.003)
                side(a, s, p, q, 1.135, 1.16, TYRE, 0.004)
        side(a, s, F0, F1, TOP, H, BLUE)
    for g in (1, -1):
        def cell(into, k, i, mat, inset=0.0, look=1):
            pts = [end_point(g, *c, inset) for c in ((COLS[k], ROWS[i]), (COLS[k + 1], ROWS[i]), (COLS[k + 1], ROWS[i + 1]), (COLS[k], ROWS[i + 1]))]
            q = [put(*p) for p in pts]
            into.quad(q if (g < 0) == (look > 0) else q[::-1], mat, smooth=True)
        for i in range(len(ROWS) - 1):
            for k in range(28):
                mat = end_paint(g, k, i)
                if mat is None:
                    cell(glass, k, i, pane)
                    continue
                cell(a, k, i, mat)
                if not inside:
                    continue
                if 0.32 < ROWS[i + 1] and ROWS[i] < 2.9:
                    cell(a, k, i, TRIM, 0.05, -1)
                for kk, ii, e0, e1 in ((k - 1, i, (k, i), (k, i + 1)), (k + 1, i, (k + 1, i), (k + 1, i + 1)), (k, i - 1, (k, i), (k + 1, i)), (k, i + 1, (k, i + 1), (k + 1, i + 1))):
                    if 0 <= kk < 28 and 0 <= ii < len(ROWS) - 1 and end_paint(g, kk, ii) is None:  # the thickness round a pane
                        a.quad([put(*end_point(g, COLS[c], ROWS[w], d)) for (c, w), d in ((e0, 0), (e1, 0), (e1, 0.05), (e0, 0.05))], TYRE, both=True)
        base = F1 + END

        def on(t, z, out):
            f, r, h = end_point(g, t, z)
            return put(f + g * out, r * 1.004, h)
        for s in (-1, 1):  # lamps, in four pieces that follow the curve
            for k in range(4):
                t0, t1 = 0.50 + 0.07 * k, 0.566 + 0.07 * k
                if s > 0:
                    t0, t1 = math.pi - t1, math.pi - t0
                z0, z1, mat = (0.80, 0.98, WHITE) if g > 0 else (0.62, 1.05, RED)
                q = [on(t0, z0, 0.014), on(t1, z0, 0.014), on(t1, z1, 0.014), on(t0, z1, 0.014)]
                a.quad(q[::-1] if g > 0 else q, mat)
        z0, z1 = (2.50, 2.76) if g > 0 else (2.60, 2.80)  # the sign: Transit/CityTraffic writes on it
        ts = [math.pi / 2 - 0.55 + 1.1 * k / 8 for k in range(9)]
        for ta, tb in zip(ts, ts[1:]):
            q = [put(f + g * 0.016, r, z) for f, r, z in (end_point(g, ta, z0), end_point(g, tb, z0), end_point(g, tb, z1), end_point(g, ta, z1))]
            a.quad(q[::-1] if g > 0 else q, DISPLAY)
        a.box((0.52, 0.02, 0.11), put(g * (base + 0.012), 0, 0.55), PAINT)
    for s in (-1, 1):  # mirrors on long arms, wipers
        pole(a, [(L / 2 - 0.22, s * 1.1, 2.62), (L / 2 + 0.10, s * 1.32, 2.66), (L / 2 + 0.16, s * 1.38, 2.45)], 0.022, BLACK, 6)
        box(a, (L / 2 + 0.11, L / 2 + 0.21), (s * 1.28, s * 1.48), (1.99, 2.41), BLACK, bevel=0.04, seg=2)
        box(a, (L / 2 + 0.104, L / 2 + 0.11), (s * 1.31, s * 1.45), (2.03, 2.37), DARK)
        pole(a, [(L / 2 + 0.005, s * 0.15, 1.20), (L / 2 - 0.02, s * 0.70, 1.62)], 0.012, BLACK, 5)
    box(a, (-L / 2 + 0.4, L / 2 - 0.4), (-HW + 0.15 + 0.32, HW - 0.15 - 0.32), (0.25, 0.335), BLACK)
    for p, q, kind in spans(-1):  # between the wheel boxes the underbody is as wide as the bus
        if kind != 'arch':
            box(a, (p, q), (-HW + 0.07, HW - 0.07), (0.30, 0.335), BLACK)
    for f, ln in ((3.2, 2.2), (-0.6, 2.6), (-3.9, 2.4)):
        box(a, (f - ln / 2, f + ln / 2), (-0.85, 0.85), (H - 0.03, H + 0.21), BLUE, bevel=0.05, seg=2)
        box(a, (f - ln / 2 + 0.25, f + ln / 2 - 0.25), (-0.65, 0.65), (H + 0.205, H + 0.235), GREY, bevel=0.01)


# ---- the inside ----
SEAT = [(-0.055, 0.93), (-0.045, 0.86), (-0.015, 0.68), (0.015, 0.54), (0.045, 0.475), (0.10, 0.445), (0.22, 0.440), (0.36, 0.455), (0.425, 0.450), (0.445, 0.425)]


def seat(a, back, r, floor=SILL, way=1, leg=True, pad=BLUE):
    """A plastic city-bus seat with a pad; back: f of its back, way: 1 looks forward."""
    def strip(line, d0, d1, wide, mat, bevel):
        hi, lo = [], []
        for i, (u, v) in enumerate(line):
            p, q = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
            d = math.hypot(q[0] - p[0], q[1] - p[1])
            n = (-(q[1] - p[1]) / d, (q[0] - p[0]) / d)  # out of the seat, towards who sits
            hi.append((u + n[0] * d1, v + n[1] * d1))
            lo.append((u + n[0] * d0, v + n[1] * d0))
        outline = [(-(back + way * u), floor + v) for u, v in hi + lo[::-1]]
        a.prism(outline, wide, mat, axis='x', at=(-r, 0, 0), bevel=bevel, smooth=True)
    strip(SEAT, -0.016, 0.010, 0.44, PANEL, 0.006)
    strip(SEAT[1:-1], 0.010, 0.032, 0.385, pad, 0.009)
    if leg:
        box(a, sorted((back + way * 0.10, back + way * 0.36)), (r - 0.03, r + 0.03), (floor + 0.37, floor + 0.43), GREY)
        box(a, sorted((back + way * 0.19, back + way * 0.25)), (r - 0.025, r + 0.025), (floor, floor + 0.40), GREY)
        box(a, sorted((back + way * 0.08, back + way * 0.38)), (r - 0.035, r + 0.035), (floor, floor + 0.015), GREY)


def pair(a, back, s, floor=SILL, way=1, legs=True):
    """Two seats side by side on side s, the grip on the corner at the aisle and a pole up to the ceiling."""
    seat(a, back, s * 0.955, floor, way, False)
    seat(a, back, s * 0.50, floor, way, legs)
    grip(a, back, s * 0.50, s, floor, way)


def grip(a, back, r, s, floor, way, up=True):
    b = back - way * 0.075
    i = r - s * 0.19
    pole(a, [(b + way * 0.03, i, floor + 0.80), (b, i, floor + 0.99), (b, i + s * 0.05, floor + 1.02), (b, i + s * 0.30, floor + 1.02), (b, i + s * 0.35, floor + 0.99), (b + way * 0.03, i + s * 0.35, floor + 0.80)], 0.014)
    if up:
        pole(a, [(b, i, floor + 0.99), (b, i, ceiling(i))])


CEILING = [(0.0, 2.60), (0.42, 2.60), (0.80, 2.565), (1.02, 2.51), (1.185, 2.435)]


def ceiling(r):
    r = abs(r)
    for (r0, z0), (r1, z1) in zip(CEILING, CEILING[1:]):
        if r <= r1:
            return z0 + (z1 - z0) * (r - r0) / (r1 - r0)
    return CEILING[-1][1]


def strap(a, f, r):
    pole(a, [(f, r, 1.985), (f, r, 1.80)], 0.009, TRIM, 5)
    ring = [(f + 0.055 * math.cos(t), r, 1.745 + 0.06 * math.sin(t)) for t in (2 * math.pi * k / 12 for k in range(16))]
    a.tube([put(*p) for p in ring], 0.010, YELLOW, seg=8, closed=True)


def room(a, glass):
    """Floor, walls, ceiling, wheel boxes, lamps."""
    for g in (1, -1):
        face(a, [(f, r, SILL) for f, r, _z in (end_point(g, t, 0.5, 0.05) for t in COLS)], FLOOR, (0, 0, 1))
    for p, q, kind in spans(-1):
        r = 0.81 if kind == 'arch' else 1.20
        face(a, [(p, -r, SILL), (q, -r, SILL), (q, r, SILL), (p, r, SILL)], FLOOR, (0, 0, 1))
    for d in DOORS:
        face(a, [(d - DOOR, 1.20, SILL), (d + DOOR, 1.20, SILL), (d + DOOR, 1.262, SILL), (d - DOOR, 1.262, SILL)], FLOOR, (0, 0, 1))
        box(a, (d - DOOR + 0.02, d + DOOR - 0.02), (1.06, 1.10), (SILL - 0.01, SILL + 0.004), YELLOW)  # line not to stand on
    for s in (-1, 1):
        for p, q, kind in spans(s):
            if kind == 'door':
                continue
            edge = [x for d in DOORS for x in (d - DOOR, d + DOOR)] if s > 0 else []
            p, q = p + 0.03 * (p in edge), q - 0.03 * (q in edge)  # room for the leaf that turns
            low = 1.06 if kind == 'arch' else SILL
            face(a, [(p, s * WALL, low), (q, s * WALL, low), (q, s * WALL, WAIST - 0.03), (p, s * WALL, WAIST - 0.03)], PANEL, (0, -s, 0))
            box(a, (p, q), (s * 1.15, s * 1.262), (WAIST - 0.035, WAIST + 0.014), TRIM, bevel=0.006)
            box(a, (p, q), (s * 1.165, s * 1.235), (2.42, 2.47), TRIM)
            box(a, (p, q), (s * 1.195, s * 1.235), (2.105, 2.145), TRIM)  # frame of the part that opens
            if kind != 'arch':
                box(a, (p, q), (s * 1.185, s * 1.20), (SILL, SILL + 0.10), TRIM)
        edges = [x for p, q, kind in spans(s) if kind == 'door' for x in (p - 0.075, q + 0.075)]
        for f in joints(s) + [F0 + 0.03, F1 - 0.03]:
            if all(abs(f - e) > 0.1 for e in edges):
                box(a, (f - 0.045, f + 0.045), (s * 1.165, s * 1.235), (WAIST - 0.02, 2.46), TRIM, bevel=0.008)
        for c in AXLES:  # wheel boxes
            line = [(1.20, 1.075), (0.825, 1.075), (0.805, 1.067), (0.80, 1.05), (0.80, SILL)]  # only what is seen from inside: the wheel is in it
            a.grid([[put(f, s * r, z) for r, z in line] for f in (c - 0.62, c, c + 0.62)], PANEL, flip=s > 0)
            for e in (-1, 1):
                face(a, [(c + e * 0.62, s * r, z) for r, z in line + [(1.20, SILL)]], PANEL, (e, 0, 0))
                face(a, [(c + e * 0.624, s * r, z) for r, z in ((0.796, SILL), (1.19, SILL), (1.19, SILL + 0.1), (0.796, SILL + 0.1))], TRIM, (e, 0, 0))
            face(a, [(f, s * 0.796, z) for f, z in ((c - 0.624, SILL), (c + 0.624, SILL), (c + 0.624, SILL + 0.1), (c - 0.624, SILL + 0.1))], TRIM, (0, -s, 0))
    # ceiling, from the wall of one side to the other
    line = [(-r, z) for r, z in CEILING[::-1]] + CEILING[1:]
    a.grid([[put(f, r, z) for r, z in line] for f in [-5.72 + 11.44 * k / 8 for k in range(9)]], PAINT, flip=True)
    for f, look in ((5.72, 1), (-5.72, -1)):
        face(a, [(f, r, z) for r, z in line] + [(f, 0.9, 2.95), (f, -0.9, 2.95)], TRIM, (look, 0, 0))
    for s in (-1, 1):
        for k in range(6):  # lamps: two lines of panels in a dark groove
            f0 = -5.35 + 1.72 * k
            pts = [(f, s * r, ceiling(r) - 0.012) for f, r in ((f0, 0.56), (f0 + 1.64, 0.56), (f0 + 1.64, 0.68), (f0, 0.68))]
            face(a, pts, WHITE, (0, 0, -1))
        for r in (0.545, 0.695):
            pole(a, [(-5.40, s * r, ceiling(r) - 0.006), (5.0, s * r, ceiling(r) - 0.006)], 0.011, TRIM, 6)
        for k in range(7):  # air outlets
            f = -4.6 + 1.5 * k
            face(a, [(x, s * r, ceiling(r) - 0.003) for x, r in ((f, 0.86), (f + 0.5, 0.86), (f + 0.5, 0.95), (f, 0.95))], TRIM, (0, 0, -1))
    for d in DOORS:  # the gear of the doors
        box(a, (d - DOOR - 0.06, d + DOOR + 0.06), (1.00, 1.17), (2.435, 2.56), PANEL, bevel=0.012)
        face(a, [(d - 0.09, 0.998, 2.46), (d + 0.09, 0.998, 2.46), (d + 0.09, 0.998, 2.52), (d - 0.09, 0.998, 2.52)], RED, (0, -1, 0))


def screen(a, glass, f, s=1, high=1.98):
    """Draught screen beside a doorway."""
    pole(a, [(f, s * 0.62, SILL), (f, s * 0.62, ceiling(0.62))])
    box(a, (f - 0.012, f + 0.012), (s * 0.64, s * 1.17), (SILL + 0.12, 1.02), PANEL, bevel=0.005)
    for z in (1.02, high):
        pole(a, [(f, s * 0.62, z), (f, s * 1.18, z)], 0.014)
    face(glass, [(f, s * 0.635, 1.03), (f, s * 1.165, 1.03), (f, s * 1.165, high - 0.01), (f, s * 0.635, high - 0.01)], CLEAR, (1, 0, 0))


def furniture(a, glass):
    # front wheel boxes: a shelf with a rail
    for s in (-1, 1):
        c = AXLES[1]
        box(a, (c - 0.56, c + 0.56), (s * 0.84, s * 1.16), (1.075, 1.09), TRIM, bevel=0.005)
        pole(a, [(c - 0.56, s * 1.10, 1.08), (c - 0.56, s * 0.83, 1.08), (c - 0.56, s * 0.83, 1.33), (c + 0.56, s * 0.83, 1.33), (c + 0.56, s * 0.83, 1.08)], 0.014)
        pole(a, [(c, s * 0.83, 1.08), (c, s * 0.83, ceiling(0.83))])
    # the left: a group of four, room for a wheelchair, one more pair
    box(a, (2.285, 2.325), (-1.18, -0.28), (SILL, 1.30), PANEL, bevel=0.006)
    pair(a, 2.20, -1, way=-1)
    pair(a, 0.78, -1)
    pair(a, -1.58, -1)
    box(a, (-0.72, 0.40), (-1.185, -1.115), (0.98, 1.24), BLUE, bevel=0.03, seg=2)  # to lean on
    box(a, (-0.76, 0.44), (-1.19, -1.16), (0.94, 1.28), TRIM, bevel=0.01)
    pole(a, [(-0.80, -1.18, 0.90), (-0.80, -1.08, 0.90), (0.48, -1.08, 0.90), (0.48, -1.18, 0.90)], 0.016)
    face(a, [(f, r, SILL + 0.003) for f, r in ((-0.80, -1.12), (0.45, -1.12), (0.45, -0.42), (-0.80, -0.42))], TRIM, (0, 0, 1))
    # the right: single seats between the front box and the middle door, a pair behind it
    for back in (1.55, 0.78):
        seat(a, back, 0.955)
        grip(a, back, 0.955, 1, SILL, 1)
    pair(a, -1.60, 1)
    # the rear wheel boxes: back to back, one step up
    c, step = AXLES[0], 0.62
    for s in (-1, 1):
        for f0, f1, r in ((c - 0.73, c - 0.62, 1.19), (c - 0.62, c + 0.62, 0.80), (c + 0.62, c + 0.90, 1.19)):  # round the wheel box
            box(a, (f0, f1), (s * 0.27, s * r), (SILL - 0.01, step), TRIM)
            face(a, [(f, s * x, step + 0.002) for f, x in ((f0, 0.275), (f1, 0.275), (f1, r), (f0, r))], FLOOR, (0, 0, 1))
        box(a, (c - 0.735, c + 0.905), (s * 0.262, s * 0.295), (step - 0.03, step + 0.006), YELLOW)
        box(a, (c - 0.45, c + 0.45), (s * 0.31, s * 0.80), (step, step + 0.40), PANEL, bevel=0.01)
        box(a, (c - 0.045, c + 0.045), (s * 0.29, s * 1.18), (step + 0.455, step + 0.90), TRIM, bevel=0.01)
        pair(a, c + 0.10, s, step, 1, False)
        pair(a, c - 0.10, s, step, -1, False)
    # the back: engine in the left corner, three seats beside it
    box(a, (-5.80, -4.42), (-1.19, -0.34), (SILL, 2.47), PANEL, bevel=0.02, seg=2)
    for k in range(7):  # its grille and its door
        box(a, (-5.20, -4.62), (-0.345, -0.332), (0.52 + 0.05 * k, 0.545 + 0.05 * k), TRIM)
    for z in (1.02, 2.30):
        box(a, (-5.66, -4.50), (-0.343, -0.336), (z, z + 0.006), TRIM)
    box(a, (-4.425, -4.412), (-1.00, -0.50), (1.25, 1.95), TRIM)
    box(a, (-4.414, -4.408), (-0.97, -0.53), (1.28, 1.92), DISPLAY)  # a screen for notices, off
    pole(a, [(-4.37, -0.42, SILL + 0.45), (-4.37, -0.42, 1.95)], 0.016)
    box(a, (-5.86, -5.22), (-0.33, 1.14), (SILL, SILL + 0.38), PANEL, bevel=0.015)
    for r in (-0.08, 0.38, 0.84):
        seat(a, -5.64, r, leg=False)
    box(a, (-5.86, -5.69), (-0.33, 1.10), (SILL + 0.36, 1.38), PANEL, bevel=0.02, seg=2)
    # beside the doorways
    for f in (3.825, 0.675, -0.775, -3.825):
        screen(a, glass, f)
    for d in DOORS[1:]:
        pole(a, [(d, 0.46, SILL), (d, 0.46, ceiling(0.46))], 0.019)
    pole(a, [(DOORS[0] - 0.02, 0.30, SILL), (DOORS[0] - 0.02, 0.30, ceiling(0.30))], 0.019)
    for f, r in ((DOORS[0] - 0.02, 0.30), (DOORS[1], 0.46), (DOORS[2], 0.46)):  # ticket machines and stop buttons
        box(a, (f - 0.085, f + 0.085), (r - 0.10, r - 0.02), (1.28, 1.55), YELLOW, bevel=0.02, seg=2)
        box(a, (f - 0.06, f + 0.06), (r - 0.104, r - 0.098), (1.42, 1.51), DISPLAY)
        box(a, (f - 0.05, f + 0.05), (r - 0.106, r - 0.098), (1.32, 1.335), TRIM)
    for f, r, z in ((0.78 - 0.075, -0.31, 1.50), (-1.58 - 0.075, -0.31, 1.50), (-1.60 - 0.075, 0.31, 1.50), (1.55 - 0.075, 0.765, 1.50), (0.675, 0.62, 1.45), (-3.825, 0.62, 1.45)):
        s = -1 if r > 0 else 1
        box(a, (f - 0.028, f + 0.028), (r - 0.024, r + 0.024), (z - 0.05, z + 0.05), YELLOW, bevel=0.008)
        a.cyl(0.016, 0.012, put(f, r + s * 0.028, z), RED, axis='x', seg=10)
    # rails under the ceiling, with straps
    for s, f0, f1 in ((-1, -4.30, 3.80), (1, -5.00, 4.95)):
        r = s * 0.31
        fs = [f0 + (f1 - f0) * k / 6 for k in range(7)]
        pole(a, [(f0, r, ceiling(r)), (f0, r, 2.06), (f0 + 0.07, r, 1.985), (f1 - 0.07, r, 1.985), (f1, r, 2.06), (f1, r, ceiling(r))])
        for f in fs[1:-1]:
            pole(a, [(f, r, 1.985), (f, r, ceiling(r))], 0.013)
        for k in range(9):
            strap(a, f0 + 0.45 + (f1 - f0 - 0.9) * k / 8, r)
    # next-stop panel over the aisle
    box(a, (3.70, 3.76), (-0.42, 0.42), (2.36, 2.56), TRIM, bevel=0.008)
    box(a, (3.692, 3.70), (-0.39, 0.39), (2.385, 2.525), DISPLAY)


def cabin(a, glass):
    """The driver's place, left front."""
    r0, r1, f0 = -1.19, -0.36, 3.93
    box(a, (f0, 5.50), (r0, r1), (SILL - 0.01, CABIN), TRIM, bevel=0.01)
    box(a, (f0, f0 + 0.04), (r0, r1), (CABIN, 1.42), PANEL, bevel=0.006)  # wall behind the seat
    box(a, (f0, f0 + 0.04), (r0, r1), (2.30, 2.56), PANEL)
    for r in (r0 + 0.02, r1 - 0.02):
        box(a, (f0 + 0.002, f0 + 0.038), (r - 0.018, r + 0.02), (1.42, 2.30), TRIM)
    face(glass, [(f0 + 0.02, r0 + 0.04, 1.42), (f0 + 0.02, r1 - 0.04, 1.42), (f0 + 0.02, r1 - 0.04, 2.30), (f0 + 0.02, r0 + 0.04, 2.30)], CLEAR, (1, 0, 0))
    box(a, (f0 + 0.04, 4.98), (r1 - 0.035, r1), (CABIN, 1.30), PANEL, bevel=0.008)  # its door
    box(a, (f0 + 0.04, 4.98), (r1 - 0.045, r1 + 0.008), (1.30, 1.33), TRIM, bevel=0.006)
    face(glass, [(f0 + 0.06, r1 - 0.018, 1.33), (4.90, r1 - 0.018, 1.33), (4.72, r1 - 0.018, 1.86), (f0 + 0.06, r1 - 0.018, 1.86)], CLEAR, (0, 1, 0))
    pole(a, [(4.93, r1 - 0.018, 1.33), (4.74, r1 - 0.018, 1.87), (f0 + 0.04, r1 - 0.018, 1.87)], 0.012, TRIM, 6)
    box(a, (4.55, 4.70), (r1, r1 + 0.012), (1.12, 1.16), BLACK, bevel=0.004)
    # seat on its column
    s = EYE[1]
    box(a, (4.24, 4.62), (s - 0.20, s + 0.20), (CABIN, CABIN + 0.05), BLACK, bevel=0.01)
    box(a, (4.33, 4.53), (s - 0.11, s + 0.11), (CABIN + 0.04, CABIN + 0.32), TYRE, bevel=0.02)
    a.box((0.50, 0.50, 0.13), put(4.46, s, CABIN + 0.39), BLUE, bevel=0.045, seg=3, rot=(-4, 0, 0))
    a.box((0.49, 0.12, 0.66), put(4.19, s, CABIN + 0.75), BLUE, bevel=0.045, seg=3, rot=(10, 0, 0))
    a.box((0.52, 0.05, 0.60), put(4.13, s, CABIN + 0.74), TRIM, bevel=0.02, seg=2, rot=(10, 0, 0))
    a.box((0.28, 0.09, 0.18), put(4.09, s, CABIN + 1.20), BLUE, bevel=0.035, seg=3, rot=(8, 0, 0))
    a.box((0.05, 0.30, 0.05), put(4.40, s + 0.28, CABIN + 0.62), TRIM, bevel=0.02, seg=2)
    # dashboard: a cowl across the whole front, higher and deeper before the driver
    def cowl(ra, rb, back, top, low, mat=TRIM):
        rows = []
        n = max(2, round((rb - ra) / 0.12))
        for k in range(n + 1):
            r = ra + (rb - ra) * k / n
            far = F1 + 0.27 * (1 - (abs(r) / 1.24) ** 3.4)
            rows.append([(back + 0.10, r, low), (back + 0.02, r, top - 0.16), (back, r, top - 0.06), (back + 0.025, r, top - 0.012), (back + 0.08, r, top), (far, r, top - 0.03)])
        a.grid([[put(*p) for p in row] for row in rows], mat, flip=True)
        for row, look in ((rows[0], -1), (rows[-1], 1)):
            face(a, row + [(row[-1][0], row[0][1], low)], mat, (0, look, 0))
    cowl(-1.17, -0.28, 5.30, 1.20, SILL)
    cowl(-0.28, 1.17, 5.50, 1.15, SILL)
    a.prism([(-5.16, 1.16), (-5.18, 1.31), (-5.22, 1.355), (-5.44, 1.30), (-5.52, 1.17)], 0.56, BLACK, axis='x', at=(-s, 0, 0), bevel=0.012)  # instruments
    for r, rr in ((s - 0.16, 0.058), (s + 0.16, 0.058)):
        m = (5.166, r, 1.237)
        a.cyl(rr, 0.012, put(*m), GREY, axis='y', seg=22)
        a.cyl(rr - 0.008, 0.014, put(m[0] - 0.001, r, 1.237), DARK, axis='y', seg=22)
        a.box((0.004, 0.003, rr * 0.8), put(m[0] - 0.009, r - 0.012, 1.25), RED, rot=(0, 35, 0))
    box(a, (5.158, 5.17), (s - 0.085, s + 0.085), (1.19, 1.285), DISPLAY)
    for k in range(6):  # switches
        box(a, (5.290, 5.31), (s + 0.31 + 0.026 * k, s + 0.33 + 0.026 * k), (1.11, 1.14), (YELLOW, PANEL, RED, PANEL, PANEL, GREY)[k], bevel=0.003)
    a.box((0.20, 0.03, 0.14), put(5.33, r1 + 0.02, 1.31), BLACK, bevel=0.01, rot=(-12, 0, -14))  # the line's computer
    a.box((0.17, 0.006, 0.11), put(5.313, r1 + 0.018, 1.312), DISPLAY, rot=(-12, 0, -14))
    # steering wheel, lying flat as in every bus
    tilt = Matrix.Translation(put(4.95, s, 1.285)) @ Matrix.Rotation(math.radians(-32), 4, 'X')
    ring = [tuple(tilt @ Vector((0.225 * math.cos(t), 0.225 * math.sin(t), 0))) for t in (2 * math.pi * k / 36 for k in range(36))]
    a.tube(ring, 0.0155, TYRE, seg=8, closed=True)
    for t in (90, 210, 330):
        d = Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), 0))
        a.tube([tuple(tilt @ (d * 0.03 + Vector((0, 0, -0.02)))), tuple(tilt @ (d * 0.22))], 0.011, BLACK, seg=6)
    a.tube([tuple(tilt @ Vector((0, 0, -0.045))), tuple(tilt @ Vector((0, 0, 0.0)))], [0.06, 0.05], BLACK, seg=16)
    pole(a, [tuple((-v.y, -v.x, v.z)) for v in (tilt @ Vector((0, 0, -0.04)),)] + [(5.22, s, 1.02), (5.30, s, CABIN)], 0.045, TRIM, 10)
    for r in (-0.13, 0.07):  # pedals
        a.box((0.09, 0.02, 0.20), put(5.24, s - r, CABIN + 0.12), BLACK, rot=(-38, 0, 0), bevel=0.006)
    box(a, (5.60, 5.72), (-0.75, 0.75), (2.44, 2.60), TRIM, bevel=0.02)  # lid of the sign
    a.box((0.30, 0.03, 0.14), put(5.55, -0.35, 2.33), BLACK, bevel=0.02, seg=2, rot=(12, 0, 0))  # mirror on the room
    box(a, (4.62, 5.45), (-1.19, -1.02), (CABIN, 1.10), PANEL, bevel=0.02)  # console under the window
    a.box((0.72, 0.012, 0.34), put(5.62, -0.72, 2.28), TYRE, rot=(-4, 0, 0))  # sun blind


def leaf():
    a = Asset('SM_GTT_Bus_Leaf', 'Vehicles', 2000, collision=False)
    w, h, t = 2 * DOOR / 2, HEAD - SILL, 0.034

    def part(f0, f1, z0, z1, mat, thick=t, **kw):
        a.box((thick, f1 - f0, z1 - z0), (0, -(f0 + f1) / 2, (z0 + z1) / 2), mat, **kw)
    part(0.0, 0.052, 0, h, BLACK, bevel=0.005)
    part(w - 0.056, w - 0.012, 0, h, BLACK, bevel=0.005)
    part(w - 0.016, w, 0, h, TYRE, t * 0.8, bevel=0.004)  # soft edge where the leaves meet
    for z0, z1 in ((0, 0.10), (0.80, 0.84), (h - 0.07, h)):
        part(0.05, w - 0.054, z0, z1, BLACK, bevel=0.004)
    for z0, z1 in ((0.10, 0.80), (0.84, h - 0.07)):
        b = bmesh.new()
        b.faces.new([b.verts.new((0, -f, z)) for f, z in ((0.05, z0), (0.05, z1), (w - 0.054, z1), (w - 0.054, z0))])
        a._add(b, CLEAR, None, smooth=False)
    # inside: a yellow rail, and a yellow line at the foot
    a.tube([(0.016, -0.10, 0.62), (0.055, -0.10, 0.66), (0.055, -0.10, 1.42), (0.016, -0.10, 1.46)], 0.012, YELLOW, seg=8)
    part(0.06, w - 0.06, 0.03, 0.06, YELLOW, t + 0.006)
    return a


def leaves():
    """(f of the hinge, mirrored) of the six leaves."""
    return [(d - DOOR, False) for d in DOORS] + [(d + DOOR, True) for d in DOORS]


def turned(hinge, mirrored, degrees):
    """The leaf where the game puts it, turned inwards by `degrees`, as a matrix in Blender's frame."""
    turn = Matrix.Rotation(math.radians(degrees), 4, 'Z')
    return Matrix.Translation(put(hinge, HINGE, SILL)) @ (Matrix.Scale(-1, 4, (0, 1, 0)) if mirrored else Matrix.Identity(4)) @ turn


def check_doors(body, door):
    """The leaves turn inwards without touching anything, and the doorways and the aisle are clear."""
    bm = body.bm.copy()
    bmesh.ops.triangulate(bm, faces=bm.faces)
    tree = BVHTree.FromBMesh(bm)
    for hinge, mirrored in leaves():
        for degrees in (0, 15, 30, 45, 60, 75, 88):
            one = door.bm.copy()
            bmesh.ops.scale(one, vec=(0.97, 0.99, 0.99), verts=one.verts, space=Matrix.Translation((0, 0.3, -1.03)))
            bmesh.ops.transform(one, matrix=turned(hinge, mirrored, degrees), verts=one.verts)
            hit = tree.overlap(BVHTree.FromBMesh(one))
            if hit:
                f = bm.faces
                f.ensure_lookup_table()
                print('LEAF', hinge, mirrored, degrees, {(body.slots[f[i].material_index], tuple(round(x, 2) for x in f[i].calc_center_median())) for i, _ in hit[:6]})
            assert not hit or degrees == 0, 'a leaf of the bus touches something'
            one.free()

    def clear(p, q):
        p, q = Vector(put(*p)), Vector(put(*q))
        hit = tree.ray_cast(p, (q - p).normalized(), (q - p).length)[0]
        assert hit is None, 'in the way at {}'.format(hit)
    for d in DOORS:
        for f in (-0.32, 0.32):
            for z in (0.5, 1.2, 1.8):
                clear((d + f, 1.6, z), (d + f, 0.66, z))
    for r in (-0.14, 0.0, 0.14):  # a way through the middle, from the dashboard to the seats at the back
        for z in (0.5, 1.2, 1.9):
            clear((5.2, r, z), (-5.1, r, z))
    eye = Vector(EYE)
    for r in (-0.9, -0.74, 0.0, 0.8):
        clear(tuple(eye), (6.1, r, 1.75))
    bm.free()


def bus():
    parked, body, glass = Asset('SM_GTT_Bus', 'Vehicles', 20000), Asset('SM_GTT_Bus_Body', 'Vehicles', 60000), Asset('SM_GTT_Bus_Glass', 'Vehicles', 2000, collision=False)
    for a in (parked, body):  # the order of the old slots, for the code that looks at them
        for m in (YELLOW, DARK, BLACK, TYRE, BLUE, WHITE, DISPLAY, PAINT, RED, GREY):
            a.slot(m)
    shell(parked, parked, DARK, False)
    shell(body, glass, CLEAR, True)
    room(body, glass)
    furniture(body, glass)
    cabin(body, glass)
    door = leaf()
    check_doors(body, door)
    for hinge, mirrored in leaves():
        for i, name in enumerate(door.slots):
            one = bmesh.new()
            vs = {}
            for f in door.bm.faces:
                if f.material_index == i:
                    one.faces.new([vs.setdefault(v, None) or vs.__setitem__(v, one.verts.new(v.co)) or vs[v] for v in f.verts])
            parked._add(one, DARK if name == CLEAR else name, turned(hinge, mirrored, 0), smooth=False)
    for f in AXLES:
        for s in (-1, 1):
            wheel(parked, RADIUS, (s * TRACK, -f, RADIUS), s)
    for a in (parked, body):
        a.collide((W, L, 2.9), (0, 0, 1.6))
    return parked, body, glass, door


def show(asset, at=(0, 0, 0), matrix=None):
    out = []
    for ob in asset._objects(False):
        if ob.name.startswith('UCX') and matrix:
            continue
        ob.matrix_world = Matrix.Translation(at) @ (matrix or Matrix.Identity(4))
        bpy.context.scene.collection.objects.link(ob)
        out.append(ob)
    return out


def main():
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    clear_glass()
    parked, body, glass, door = bus()
    if 'dry' not in words:
        for a in (parked, body, glass, door):
            a.export()
    parked.place((6, 0, 0))
    show(body)
    show(glass)
    for c in (HINGE and AXLES):  # the wheels the game puts on the body
        for s in (-1, 1):
            w = Asset('SM_Car_Wheel', 'Vehicles', 3000, collision=False)
            wheel(w, RADIUS, (s * TRACK, -c, RADIUS), s)
            show(w)
    swing = [(ob, h, m) for h, m in leaves() for ob in show(door, matrix=turned(h, m, 0))]
    if 'dry' not in words:
        nt.save('GTT_Bus')
        nt.write_qa('A6_Bus', [parked, body, glass, door])
    if 'none' in words:
        return
    draft = 'draft' in words
    wanted = [w for w in words if w not in ('draft', 'dry')]
    k, samples = (0.6, 10) if draft else (1.0, 28)
    nt.studio(put(0, 0, 1.5), put(8.5, 12.5, 2.4), 36, sun=(50, 0, -35))
    scene = bpy.context.scene
    scene.cycles.transparent_max_bounces = 24
    lit = next(n for n in bpy.data.materials[WHITE].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')  # as the game does
    lit.inputs['Emission Color'].default_value, lit.inputs['Emission Strength'].default_value = (1, 0.97, 0.9, 1), 1.5
    for f in (-4.2, -1.4, 1.4, 4.0):  # the ceiling's lamps, only for the pictures
        light = bpy.data.lights.new('Lamp', 'AREA')
        light.energy, light.size = 22, 1.2
        ob = bpy.data.objects.new('Lamp', light)
        ob.location = put(f, 0, 2.45)
        scene.collection.objects.link(ob)
    shots = {  # name: (degrees of the leaves, target, eye, lens, size)
        '': (0, (0.3, 0, 1.45), (10.2, 9.0, 2.2), 36, (1400, 800)), '_Side': (88, (0, 0, 1.5), (0, 17, 1.7), 45, (1500, 480)),
        '_Left': (0, (0, 0, 1.45), (9.0, -9.5, 2.2), 36, (1400, 800)), '_Back': (88, (-0.4, 0, 1.45), (-10.2, 8.6, 2.3), 36, (1400, 800)),
        '_Door': (88, (-0.15, -0.3, 1.25), (-0.05, 4.2, 1.65), 26, (1200, 900)), '_Inside': (88, (-4.5, 0.05, 1.2), (4.6, 0.05, 1.85), 20, (1200, 900)),
        '_Inside_Front': (0, (5.5, -0.12, 1.35), (-4.9, 0.1, 1.9), 22, (1200, 900)), '_Cabin': (0, (5.6, -0.62, 1.25), (3.35, 0.15, 2.05), 20, (1200, 900)),
        '_Driver': (0, (6.5, EYE[1] + 0.1, 1.50), EYE, 18, (1200, 800))}
    for name, (degrees, target, eye, lens, size) in shots.items():
        if wanted and (name[1:] or 'Front') not in wanted:
            continue
        for ob, h, m in swing:
            ob.matrix_world = turned(h, m, degrees)
        for ob in scene.objects:
            if ob.name.split('.')[0] == 'SM_GTT_Bus':
                ob.hide_render = True
        nt.camera(put(*target), put(*eye), lens)
        scene.camera.data.clip_start = 0.02
        nt.render(nt.ART / 'renders' / ('A6_Bus' + name + '.jpg'), (round(size[0] * k), round(size[1] * k)), samples)


if __name__ == '__main__':
    main()
