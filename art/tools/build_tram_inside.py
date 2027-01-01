"""The inside of the GTT tram, Hitachi series 8000 (A3): used by build_tram.py, which makes the shell around it.

Published about the real one (Sustainable Bus, 8 and 12 September 2023, with the maker's side view and floor plan; Hitachi Rail's page of
the Turin tram; Ferrovie.it): 36 seats, low floor, five bodies with two double doors of 1.30 m in the second and fourth, blue floor,
blue and yellow seats (the yellow ones for who needs them), two places for wheelchairs, a seat near the first door with room for a guide
dog, handrails and hanging grips everywhere, large windows with glass up into the roof, push buttons for the stop, line displays inside.
From the floor plan: single seats back to back over the wheels (eight in each module on a bogie), six seats in a row in the rear door
module, the wheelchairs and three seats in the front one, a bench of three at the very back, the driver in the middle of the cab.
The floor at 35 cm is that of the other trams of the same family (Sirio, Hitachi Rail's pages), not published for Turin.

Invented: every other measure and shape; which seats are yellow, colours of walls, poles and bellows; the modules of this project have
other lengths than the real ones, so the places of the seats along them too; the third seat of the front door module is a folding one
in the wheelchair place; the driver's cab (partition, desk, screens, levers), ticket machines, screens (off, no text), lamps, bellows.
No photo of the inside was used. No logos, no readable signs.

Everything is written as (f, r, z): forward of the module's pivot, to the tram's right, up from the rail. Unreal: the same, in cm.
"""
import math

import bpy  # noqa: F401 (first: it makes bmesh importable)
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from build_bus import CLEAR, box, face, pole, put, seat, strap

DARK, RUBBER, BLACK, GREY = 'M_Glass_Dark', 'M_Rubber_Black', 'M_Metal_Black', 'M_Metal_Grey'
WHITE, RED, DISPLAY = 'M_Light_White', 'M_Light_Red', 'M_Display'
YELLOW, BLUE, CEILING = 'M_GTT_Yellow', 'M_GTT_Blue', 'M_Paint_White'
PANEL, TRIM, FLOOR = 'M_Seat_Grey', 'M_Panel_Dark', 'M_Hard_Court_Blue'

SILL = 0.35  # the floor
WALL = 1.13  # inside face of the sides
WAIST, MID, TOP = 1.02, 2.50, 2.80  # of the windows
HEAD = 2.155  # top of the doorways: 5 mm over the leaves
SEAT_R, WHEELS = 0.87, 0.90  # middle of the single seats; of the seat boxes, from the middle of the bogie
NARROW, WIDE = (0.68, 2.24), (0.78, 2.32)  # half width and top of the way between modules: the first goes into the second
SLEEVE = 0.25  # how far the bellows of a door module go beyond its end (the next module starts at 0.10)
CAB, WALL_F, EYE = 0.50, 0.95, (1.95, 0.0, 1.72)  # cab module: floor of the driver, partition, eye
LINE = [(0.0, 2.60), (0.60, 2.60), (0.68, 2.63), (1.09, 2.79)]  # the ceiling rises to the top of the upper panes


def ceiling(r):
    r = abs(r)
    for (r0, z0), (r1, z1) in zip(LINE, LINE[1:]):
        if r <= r1:
            return z0 + (z1 - z0) * (r - r0) / (r1 - r0)
    return LINE[-1][1]


def rib(a, s, f0, f1, z0, z1, depth, mat=TRIM):
    """A bar that follows the side from within; s = 1: the tram's right."""
    zs = [z0] + [z for z in (1.02, 1.8, 2.50, 2.58, 2.75) if z0 + 0.02 < z < z1 - 0.02] + [z1]
    for za, zb in zip(zs, zs[1:]):
        (ia, oa), (ib, ob) = [(s * (a.half(z) - depth), s * (a.half(z) - 0.006)) for z in (za, zb)]
        face(a, [(f0, ia, za), (f1, ia, za), (f1, ib, zb), (f0, ib, zb)], mat, (0, -s, 0))
        face(a, [(f0, oa, za), (f1, oa, za), (f1, ob, zb), (f0, ob, zb)], mat, (0, s, 0))
        for f, look in ((f0, -1), (f1, 1)):
            face(a, [(f, ia, za), (f, oa, za), (f, ob, zb), (f, ib, zb)], mat, (look, 0, 0))
    for z, look in ((z0, -1), (z1, 1)):
        i, o = s * (a.half(z) - depth), s * (a.half(z) - 0.006)
        face(a, [(f0, i, z), (f1, i, z), (f1, o, z), (f0, o, z)], mat, (0, 0, look))


def windows(a, s, f0, f1, marks):
    """What is round the panes of a stretch of the side, and the wall under them. marks: the joints between the panes."""
    face(a, [(f0, s * WALL, SILL), (f1, s * WALL, SILL), (f1, s * WALL, WAIST - 0.03), (f0, s * WALL, WAIST - 0.03)], PANEL, (0, -s, 0))
    box(a, (f0, f1), (s * (WALL - 0.008), s * (WALL + 0.004)), (SILL, SILL + 0.10), TRIM)
    for z0, z1, depth in ((WAIST - 0.04, WAIST + 0.014, 0.085), (2.095, 2.125, 0.035), (MID - 0.034, MID + 0.034, 0.05), (TOP - 0.025, TOP + 0.02, 0.06)):
        rib(a, s, f0, f1, z0, z1, depth)
    for f in marks:
        rib(a, s, f - 0.035, f + 0.035, WAIST, TOP, 0.055)
    for f, d in ((f0, 1), (f1, -1)):
        rib(a, s, *sorted((f + d * 0.002, f + d * 0.05)), WAIST, TOP, 0.055)


def way_line(way):
    """Outline of the opening between two modules, from the floor on the right over the top to the floor on the left."""
    hw, top = way
    right = [(hw, SILL), (hw, top - 0.20), (hw - 0.03, top - 0.09), (hw - 0.09, top - 0.03), (hw - 0.20, top)]
    return right + [(-r, z) for r, z in right[::-1]]


def holed(a, f, outline, hole, mat, look):
    """A flat wall across the tram with the opening cut out."""
    b = bmesh.new()
    edges = []
    for line in (outline, hole):
        vs = [b.verts.new(put(f, r, z)) for r, z in line]
        edges += [b.edges.new((v, vs[(i + 1) % len(vs)])) for i, v in enumerate(vs)]
    bmesh.ops.triangle_fill(b, use_beauty=True, use_dissolve=False, edges=edges)
    b.normal_update()
    for g in b.faces:
        if g.normal.y * -look < 0:
            g.normal_flip()
    a._add(b, mat, None, smooth=False)


def end(a, f, sign, narrow):
    """The end of a module: wall with the opening and its piece of the bellows. sign: where the next module is."""
    way = way_line(NARROW if narrow else WIDE)
    hole = [(r * 1.022, SILL + (z - SILL) * 1.008) for r, z in way] if narrow else way  # room for the folds
    zs = [0.22, 0.45, 0.95, 1.8, 2.50, 2.58, 2.75, 2.92, 3.03, 3.10, 3.13]
    for inset, at, mat, look in ((0.0, f, RUBBER, sign), (0.02, f - sign * 0.03, PANEL, -sign)):
        half = [(a.half(z) - inset, z) for z in zs]
        holed(a, at, half + [(-r, z) for r, z in half[::-1]], hole, mat, look)
    f0, reach = f - sign * 0.034, SLEEVE + 0.034 if narrow else 0.084
    n = 16 if narrow else 2

    def ring(x, out):  # the outline moved outwards
        hw, top = NARROW if narrow else WIDE
        return [put(x, r * (hw + out) / hw, SILL + (z - SILL) * (top + out - SILL) / (top - SILL)) for r, z in way]
    folds = [ring(f0 + sign * reach * k / n, 0.014 * (k % 2) if narrow else 0.0) for k in range(n + 1)]
    a.grid(folds, RUBBER, smooth=False, flip=sign < 0)
    a.grid([ring(f, 0.03), ring(f0 + sign * reach, 0.03)], RUBBER, flip=sign > 0)
    a.grid([folds[-1], ring(f0 + sign * reach, 0.03)], RUBBER, smooth=False, flip=sign < 0)
    a.grid([ring(f0, 0.0), ring(f0, 0.045)], TRIM, smooth=False, flip=sign > 0)  # frame round the opening, in the room
    w = NARROW[0] if narrow else WIDE[0]
    face(a, [(f - sign * 0.032, -w, SILL), (f, -w, SILL), (f, w, SILL), (f - sign * 0.032, w, SILL)], FLOOR, (0, 0, 1))
    if narrow:  # the plate over the joint: its round end turns on the floor of the next module
        reach = SLEEVE + 0.02
        disc = [(f + sign * (reach - 0.66 + 0.66 * math.cos(t)), 0.66 * math.sin(t)) for t in (2 * math.pi * k / 40 for k in range(40))]
        a.prism([(-r, -x) for x, r in disc], 0.008, GREY, axis='z', at=(0, 0, SILL + 0.003))
        box(a, (f + sign * 0.002, f + sign * 0.13), (-0.765, 0.765), (SILL - 0.02, SILL + 0.0055), GREY)


def room(a, f0, f1):
    """Floor, ceiling, lamps, rails with hanging grips."""
    face(a, [(f0, -1.16, SILL), (f1, -1.16, SILL), (f1, 1.16, SILL), (f0, 1.16, SILL)], FLOOR, (0, 0, 1))
    line = [(-r, z) for r, z in LINE[:0:-1]] + LINE[1:]
    a.grid([[put(f, r, z) for r, z in line] for f in (f0, (f0 + f1) / 2, f1)], CEILING, flip=True)
    n = max(1, round((f1 - f0) / 1.5))
    step = (f1 - f0 - 0.20) / n
    for s in (-1, 1):
        for k in range(n):
            x0, x1 = f0 + 0.10 + step * k + 0.02, f0 + 0.10 + step * (k + 1) - 0.02
            face(a, [(x0, s * 0.45, 2.592), (x1, s * 0.45, 2.592), (x1, s * 0.56, 2.592), (x0, s * 0.56, 2.592)], WHITE, (0, 0, -1))
        for r in (0.44, 0.57):
            box(a, (f0 + 0.08, f1 - 0.08), (s * r - 0.007, s * r + 0.007), (2.585, 2.603), TRIM)
        r, x0, x1 = s * 0.38, f0 + 0.22, f1 - 0.22
        pole(a, [(x0, r, 2.60), (x0, r, 2.06), (x0 + 0.07, r, 1.985), (x1 - 0.07, r, 1.985), (x1, r, 2.06), (x1, r, 2.60)])
        m = max(2, round((x1 - x0) / 0.62))
        for k in range(1, m):
            f = x0 + (x1 - x0) * k / m
            strap(a, f, r)
            if k % 3 == 0:
                pole(a, [(f, r, 1.985), (f, r, 2.60)], 0.013)
    for k in range(n):  # air outlets along the middle
        c = f0 + 0.10 + step * (k + 0.5)
        box(a, (c - 0.30, c + 0.30), (-0.05, 0.05), (2.594, 2.603), TRIM)
    a.lathe([(0.001, 2.535), (0.035, 2.545), (0.055, 2.575), (0.06, 2.602)], put(f0 + 0.55, 0.20, 0), BLACK, seg=12)  # camera


def button(a, f, r, z, look):
    """Request button on a pole; look: the side (r) it faces."""
    box(a, (f - 0.028, f + 0.028), (r - 0.024, r + 0.024), (z - 0.055, z + 0.055), YELLOW, bevel=0.008)
    a.cyl(0.017, 0.012, put(f, r + look * 0.028, z), RED, axis='x', seg=12)


def grip(a, back, s, way, up=True):
    """Handle on the back of a single seat, with the pole at the aisle."""
    b, i, o = back - way * 0.075, s * 0.645, s * 1.06
    pole(a, [(b + way * 0.03, i, SILL + 0.80), (b, i, SILL + 0.97), (b, i + s * 0.04, SILL + 1.01), (b, o - s * 0.04, SILL + 1.01), (b, o, SILL + 0.97), (b + way * 0.03, o, SILL + 0.80)], 0.014)
    if up:
        pole(a, [(b, i, SILL + 0.97), (b, i, ceiling(i) + 0.005)])


def over_wheels(a, bogie, yellow=()):
    """Eight single seats in four boxes over the wheels of a bogie. yellow: the (box, way) with a yellow pad on both sides."""
    for e in (-1, 1):
        c = bogie + e * WHEELS
        for s in (-1, 1):
            box(a, (c - 0.50, c + 0.50), (s * 0.60, s * 1.135), (SILL - 0.01, SILL + 0.415), PANEL, bevel=0.012)
            box(a, (c - 0.506, c + 0.506), (s * 0.594, s * 1.13), (SILL, SILL + 0.10), TRIM)
            box(a, (c - 0.045, c + 0.045), (s * 0.63, s * 1.12), (SILL + 0.40, SILL + 0.91), TRIM, bevel=0.01)
            for way in (-1, 1):
                seat(a, c + way * 0.10, s * SEAT_R, SILL, way, False, YELLOW if (e, way) in yellow else BLUE)
            pole(a, [(c, s * 0.60, SILL + 0.41), (c, s * 0.60, ceiling(0.60) + 0.005)])
            pole(a, [(c, s * 0.60, SILL + 0.98), (c, s * 1.09, SILL + 0.98)], 0.014)
            button(a, c, s * 0.60, 1.50, -s)


def notice(a, f, look, z=2.36):
    """Screen with the next stop, over the way to the next module. look: the way it faces."""
    box(a, (f - 0.025, f + 0.025), (-0.42, 0.42), (z, z + 0.17), TRIM, bevel=0.008)
    face(a, [(f + look * 0.027, r, h) for r, h in ((-0.39, z + 0.02), (0.39, z + 0.02), (0.39, z + 0.15), (-0.39, z + 0.15))], DISPLAY, (look, 0, 0))
    for r in (-0.30, 0.30):
        pole(a, [(f, r, z + 0.16), (f, r, 2.603)], 0.012, TRIM, 6)


def ticket(a, f, r, s):
    """Ticket machine on a pole, facing the aisle."""
    box(a, (f - 0.085, f + 0.085), (r - s * 0.02, r - s * 0.11), (1.28, 1.56), YELLOW, bevel=0.02, seg=2)
    box(a, (f - 0.06, f + 0.06), (r - s * 0.105, r - s * 0.114), (1.42, 1.52), DISPLAY)
    box(a, (f - 0.05, f + 0.05), (r - s * 0.105, r - s * 0.117), (1.32, 1.335), TRIM)


def wall_rail(a, s, f0, f1, z=1.16):
    r = s * (WALL - 0.055)
    pole(a, [(f0, s * (WALL + 0.02), z), (f0, r, z), (f1, r, z), (f1, s * (WALL + 0.02), z)], 0.015)


def standing(a, f0, f1):
    """Room to stand at the end of a module on a bogie: rails at the sides and a pad to lean on."""
    for s in (-1, 1):
        wall_rail(a, s, f0, f1)
        box(a, (f0 + 0.05, f1 - 0.05), (s * (WALL - 0.045), s * (WALL + 0.005)), (0.84, 0.97), BLUE, bevel=0.02, seg=2)


def doorway(a, c, door):
    """Jambs, threshold, lintel and door gear of a double door; c: its middle, door: half its width."""
    for e, d in ((c - door, 1), (c + door, -1)):
        box(a, (e, e + d * 0.03), (1.06, 1.205), (0.22, HEAD + 0.01), BLACK)
        for back in (False, True):  # the thickness of the wall beside it
            a.grid([[put(e, 1.05, z), put(e, a.half(z), z)] for z in (SILL, WAIST, HEAD, MID, TOP)], TRIM, smooth=False, flip=back)
    box(a, (c - door + 0.03, c + door - 0.03), (1.08, 1.205), (0.22, SILL + 0.002), GREY)
    box(a, (c - door + 0.03, c + door - 0.03), (1.06, 1.10), (SILL - 0.01, SILL + 0.005), YELLOW)
    box(a, (c - door, c + door), (1.00, 1.250), (HEAD, 2.20), BLACK)
    box(a, (c - door - 0.05, c + door + 0.05), (1.00, 1.125), (2.19, 2.765), PANEL, bevel=0.01)
    face(a, [(c - door + 0.05, 1.02, HEAD - 0.002), (c + door - 0.05, 1.02, HEAD - 0.002), (c + door - 0.05, 1.10, HEAD - 0.002), (c - door + 0.05, 1.10, HEAD - 0.002)], WHITE, (0, 0, -1))
    face(a, [(f, 0.998, z) for f, z in ((c - 0.10, 2.26), (c + 0.10, 2.26), (c + 0.10, 2.31), (c - 0.10, 2.31))], RED, (0, -1, 0))  # doors closing
    for f in (c - 0.42, c + 0.42):  # lids
        box(a, (f - 0.012, f + 0.012), (0.992, 1.0), (2.36, 2.40), TRIM)


def screen(a, f):
    """Low draught screen with a pane beside a doorway."""
    pole(a, [(f, 0.70, SILL), (f, 0.70, ceiling(0.70) + 0.005)])
    box(a, (f - 0.012, f + 0.012), (0.72, 1.125), (SILL + 0.10, 1.00), PANEL, bevel=0.005)
    for z in (1.00, 1.80):
        pole(a, [(f, 0.70, z), (f, 1.11, z)], 0.014)
    face(a.glass, [(f, 0.715, 1.015), (f, 1.115, 1.015), (f, 1.115, 1.787), (f, 0.715, 1.787)], CLEAR, (1, 0, 0))


def door_module(a, index, doors, door):
    L = a.L / 2
    room(a, -L + 0.03, L - 0.03)
    for c in doors:
        doorway(a, c, door)
    for f in (doors[0] - door - 0.045, doors[0] + door + 0.045, doors[1] - door - 0.045, doors[1] + door + 0.045):
        screen(a, f)
    # between the doors: a pad to lean on, the ticket machine on a pole
    box(a, (-0.27, 0.27), (WALL - 0.05, WALL + 0.005), (0.84, 1.00), BLUE, bevel=0.02, seg=2)
    pole(a, [(0, 0.62, SILL), (0, 0.62, ceiling(0.62) + 0.005)], 0.019)
    ticket(a, 0, 0.62, 1)
    for f in (doors[0] + door + 0.045, doors[1] - door - 0.045):
        button(a, f, 0.70, 1.50, -1)
    for f, look in ((-L + 0.10, 1), (L - 0.10, -1)):
        notice(a, f, look)
    if index == 3:  # six seats in a row, those opposite the doors in yellow
        for k in range(6):
            back = -2.05 + 0.68 * k
            seat(a, back, -SEAT_R, pad=YELLOW if k in (1, 4) else BLUE)
            grip(a, back, -1, 1, k % 2 == 0)
            if k % 2 == 0:
                button(a, back - 0.075, -0.645, 1.50, 1)
        return
    # two seats near the first door (the guide dog lies beside the front one), then the two places for wheelchairs
    for back in (0.66, 1.36):
        seat(a, back, -SEAT_R, pad=YELLOW)
        grip(a, back, -1, 1)
        button(a, back - 0.075, -0.645, 1.50, 1)
    for f0, f1 in ((-0.74, 0.46), (-2.02, -0.82)):
        box(a, (f1 - 0.03, f1 + 0.01), (-1.12, -0.74), (0.78, 1.42), TRIM, bevel=0.012)  # back rest for who travels in a wheelchair
        box(a, (f1 - 0.065, f1 - 0.03), (-1.08, -0.78), (0.90, 1.38), BLUE, bevel=0.015, seg=2)
        box(a, (f1 - 0.03, f1 + 0.01), (-1.12, -1.06), (SILL, 0.80), TRIM)
        pole(a, [(f1 - 0.01, -0.72, SILL), (f1 - 0.01, -0.72, ceiling(0.72) + 0.005)])
        wall_rail(a, -1, f0 + 0.06, f1 - 0.10, 0.94)
        w = 0.03
        for p, q, r0, r1 in ((f0, f1, -0.62, -0.62 + w), (f0, f0 + w, -1.12, -0.62), (f1 - w, f1, -1.12, -0.62)):  # marks on the floor
            face(a, [(p, r0, SILL + 0.003), (q, r0, SILL + 0.003), (q, r1, SILL + 0.003), (p, r1, SILL + 0.003)], YELLOW, (0, 0, 1))
        box(a, (f0 + 0.50, f0 + 0.58), (-1.12, -1.09), (1.10, 1.24), YELLOW, bevel=0.008)  # low button, to ask for the stop or for help
        a.cyl(0.026, 0.012, put(f0 + 0.54, -1.086, 1.19), RED, axis='x', seg=14)
        a.cyl(0.018, 0.012, put(f0 + 0.54, -1.086, 1.13), BLUE, axis='x', seg=12)
    # the folding seat, up against the wall
    box(a, (-1.62, -1.20), (-1.12, -1.075), (0.80, 1.22), PANEL, bevel=0.015, seg=2)
    box(a, (-1.60, -1.22), (-1.078, -1.03), (0.50, 0.90), YELLOW, bevel=0.018, seg=2)


def middle_module(a):
    L = a.L / 2
    room(a, -L + 0.03, L - 0.03)
    over_wheels(a, 0.0)
    for f0, f1 in ((-L + 0.45, -1.62), (1.62, L - 0.45)):
        standing(a, f0, f1)
    for f, look in ((-L + 0.10, 1), (L - 0.10, -1)):
        notice(a, f, look, 2.38)


def rear_module(a, s0, nose):
    """nose(t, z, inset): a point of the rounded end, t from the right (0) to the left (pi)."""
    L = a.L / 2
    room(a, s0, L - 0.03)
    over_wheels(a, 0.4, ((1, 1), (1, -1)))
    standing(a, 1.95, L - 0.45)
    notice(a, L - 0.10, -1, 2.38)
    ts = [math.pi * k / 40 for k in range(41)]
    face(a, [(*nose(t, 0.5, 0.045)[:2], SILL) for t in ts], FLOOR, (0, 0, 1))
    rows = []
    for k in range(13):  # the ceiling narrows with the rounded end
        f, r, _z = nose(math.pi / 2 * k / 12, 2.7, 0.03)
        rows.append([put(f, x / LINE[-1][0] * abs(r), z) for x, z in [(-x, z) for x, z in LINE[:0:-1]] + LINE[1:]])
    a.grid(rows, CEILING)
    # the lounge: three seats across the back, a shelf behind them under the rear window
    box(a, (-2.96, -2.36), (-0.79, 0.79), (SILL, SILL + 0.415), PANEL, bevel=0.015)
    box(a, (-2.965, -2.354), (-0.796, 0.796), (SILL, SILL + 0.10), TRIM)
    for r in (-0.51, 0.0, 0.51):
        seat(a, -2.70, r, leg=False)
    for front, z0, z1, mat in ((-2.79, SILL, 1.205, PANEL), (-2.78, 1.205, 1.225, TRIM)):
        edge = [q for q in (nose(math.pi * k / 120, SILL if z0 == SILL else 1.2, 0.05) for k in range(121)) if q[0] < front]
        r = next(x / 200 for x in range(240, 0, -1) if nose(None, SILL, 0.05, x / 200)[0] < front)
        a.prism([(-x, -f) for f, x in [(front, r)] + [q[:2] for q in edge] + [(front, -r)]], z1 - z0, mat, axis='z', at=(0, 0, (z0 + z1) / 2))
    for s in (-1, 1):
        box(a, (-2.80, -2.38), (s * 0.80, s * 0.94), (SILL, 0.99), PANEL, bevel=0.02, seg=2)  # arm rests at the sides
        box(a, (-2.80, -2.36), (s * 0.79, s * 0.95), (0.985, 1.01), TRIM, bevel=0.008)
        pole(a, [(-2.33, s * 0.84, SILL), (-2.33, s * 0.84, ceiling(0.84) - 0.01)])
        button(a, -2.33, s * 0.84, 1.50, -s)
    pole(a, [(-2.33, -0.84, 2.02), (-2.33, 0.84, 2.02)], 0.015)


def cab_module(a, s0, nose):
    """Passengers up to the partition, then the driver."""
    L = a.L / 2
    room(a, -L + 0.03, WALL_F)
    over_wheels(a, -1.0, ((-1, -1), (-1, 1)))
    standing(a, -L + 0.45, -2.62)
    notice(a, -L + 0.10, 1, 2.38)
    f0, f1 = WALL_F - 0.02, WALL_F + 0.03
    # partition: panels, a door in the middle, panes
    for r0, r1, z0, z1 in ((-1.135, -0.36, CAB - 0.16, 1.16), (0.36, 1.135, CAB - 0.16, 1.16), (-0.33, 0.33, SILL + 0.01, 1.16), (-1.10, 1.10, 2.10, 2.80)):
        box(a, (f0, f1), (r0, r1), (z0, z1), PANEL, bevel=0.005)
    for r, w in ((-1.115, 0.045), (-0.345, 0.03), (0.345, 0.03), (1.115, 0.045)):
        box(a, (f0 - 0.004, f1 + 0.004), (r - w / 2, r + w / 2), (SILL, 2.72), TRIM)
    box(a, (f0 - 0.006, f1 + 0.006), (-1.11, 1.11), (1.15, 1.18), TRIM)
    box(a, (f0 - 0.006, f1 + 0.006), (-1.11, 1.11), (2.08, 2.11), TRIM)
    m = (f0 + f1) / 2
    for r0, r1 in ((-1.10, -0.36), (-0.33, 0.33), (0.36, 1.10)):
        face(a.glass, [(m, r0, 1.18), (m, r1, 1.18), (m, r1, 2.08), (m, r0, 2.08)], CLEAR, (1, 0, 0))
    for f, d in ((f0, -1), (f1, 1)):  # handle
        pole(a, [(f, 0.26, 1.06), (f + d * 0.045, 0.26, 1.06), (f + d * 0.045, 0.15, 1.06)], 0.011, BLACK, 6)
    notice(a, f0 - 0.04, -1, 2.19)
    wall_rail_f = f0 - 0.06
    for s in (-1, 1):
        pole(a, [(f0, s * 1.02, 1.06), (wall_rail_f, s * 1.02, 1.06), (wall_rail_f, s * 0.44, 1.06), (f0, s * 0.44, 1.06)], 0.015)
    # floor one step up, ceiling
    ts = [math.pi * k / 40 for k in range(41)]
    face(a, [(f1 - 0.02, 1.12, CAB), *[nose(t, CAB, 0.045) for t in ts], (f1 - 0.02, -1.12, CAB)], TRIM, (0, 0, 1))
    face(a, [(f1 - 0.02, 1.13, MID), *[nose(t, MID, 0.045) for t in ts], (f1 - 0.02, -1.13, MID)], CEILING, (0, 0, -1))
    face(a, [(1.3, -0.25, MID - 0.006), (1.9, -0.25, MID - 0.006), (1.9, 0.25, MID - 0.006), (1.3, 0.25, MID - 0.006)], WHITE, (0, 0, -1))
    for s in (-1, 1):  # low cupboards beside the seat
        box(a, (f1, 1.95), (s * 0.80, s * 1.12), (CAB, 0.99), PANEL, bevel=0.015)
        box(a, (f1, 1.96), (s * 0.79, s * 1.12), (0.985, 1.005), TRIM, bevel=0.005)
    # seat on its column, arm rests with the two levers
    e = EYE[0]
    box(a, (e - 0.24, e + 0.22), (-0.22, 0.22), (CAB, CAB + 0.05), BLACK, bevel=0.01)
    box(a, (e - 0.12, e + 0.10), (-0.11, 0.11), (CAB + 0.04, CAB + 0.34), RUBBER, bevel=0.02)
    a.box((0.50, 0.50, 0.12), put(e + 0.03, 0, CAB + 0.40), BLUE, bevel=0.045, seg=3, rot=(-4, 0, 0))
    a.box((0.49, 0.12, 0.64), put(e - 0.25, 0, CAB + 0.76), BLUE, bevel=0.045, seg=3, rot=(10, 0, 0))
    a.box((0.52, 0.05, 0.58), put(e - 0.31, 0, CAB + 0.75), TRIM, bevel=0.02, seg=2, rot=(10, 0, 0))
    a.box((0.27, 0.09, 0.18), put(e - 0.35, 0, CAB + 1.21), BLUE, bevel=0.035, seg=3, rot=(8, 0, 0))
    for s in (-1, 1):
        box(a, (e - 0.20, e + 0.34), (s * 0.29, s * 0.40), (CAB + 0.60, CAB + 0.66), TRIM, bevel=0.02, seg=2)
        box(a, (e - 0.16, e - 0.08), (s * 0.24, s * 0.34), (CAB + 0.38, CAB + 0.62), BLACK, bevel=0.01)
        pole(a, [(e + 0.27, s * 0.345, CAB + 0.65), (e + 0.29, s * 0.345, CAB + 0.76)], 0.011, GREY)
        a.lathe([(0.001, 0), (0.026, 0.006), (0.032, 0.03), (0.024, 0.056), (0.001, 0.064)], put(e + 0.292, s * 0.345, CAB + 0.75), RED if s > 0 else BLACK, seg=14)
        for k in range(4):
            a.cyl(0.011, 0.01, put(e + 0.20 - 0.05 * k, s * 0.345, CAB + 0.664), (GREY, YELLOW, RED, BLUE)[k], seg=10)
    # the desk goes round the driver and up to the windscreen
    rows = []
    for k in range(25):
        r = -1.0 + 2.0 * k / 24
        back, far = 2.56 - 0.62 * abs(r) ** 2.2, nose(None, 1.06, 0.045, r)[0]
        rows.append([put(*p) for p in ((back + 0.14, r, CAB), (back + 0.03, r, 0.93), (back, r, 1.06), (back + 0.02, r, 1.10), (back + 0.07, r, 1.115), (far, r, 1.04))])
    a.grid(rows, TRIM, flip=True)
    for row, look in ((rows[0], -1), (rows[-1], 1)):
        pts = [(-p[1], -p[0], p[2]) for p in row]
        face(a, pts + [(pts[-1][0], pts[0][1], CAB)], TRIM, (0, look, 0))
    for r, w, turn in ((-0.34, 0.26, 16), (0.0, 0.34, 0), (0.34, 0.26, -16)):  # screens, leaning back
        at = (2.74 - 0.10 * abs(r) / 0.34, r, 1.185)
        a.box((w, 0.05, 0.17), put(*at), BLACK, bevel=0.012, seg=2, rot=(28, 0, turn))
        lean = Matrix.Rotation(math.radians(28), 3, 'X') @ Matrix.Rotation(math.radians(turn), 3, 'Z')
        a.box((w - 0.03, 0.004, 0.14), tuple(Vector(put(*at)) + lean @ Vector((0, 0.0265, 0))), DISPLAY, rot=(28, 0, turn))
    for k in range(9):  # switches
        r = -0.24 + 0.06 * k
        a.cyl(0.013, 0.014, put(2.625, r, 1.118), (GREY, GREY, YELLOW, GREY, RED, GREY, BLUE, GREY, GREY)[k], seg=10)
    for r in (-0.10, 0.10):  # pedals
        a.box((0.10, 0.02, 0.20), put(2.52, r, CAB + 0.11), BLACK, rot=(-38, 0, 0), bevel=0.006)
    pole(a, [(2.60, 0.56, 1.11), (2.57, 0.55, 1.22), (2.52, 0.53, 1.30)], 0.008, BLACK, 6)  # microphone
    for s in (-1, 1):  # screens of the outside cameras, on the pillars
        a.box((0.17, 0.035, 0.26), put(2.42, s * 0.90, 1.52), BLACK, bevel=0.01, seg=2, rot=(0, 0, -s * 38))
        out = Matrix.Rotation(math.radians(-s * 38), 3, 'Z') @ Vector((0, 0.019, 0))
        a.box((0.145, 0.004, 0.235), tuple(Vector(put(2.42, s * 0.90, 1.52)) + out), DISPLAY, rot=(0, 0, -s * 38))
        pole(a, [(2.45, s * 0.93, 1.40), (2.47, s * 0.95, 1.06)], 0.014, BLACK, 6)
    a.box((1.3, 0.010, 0.13), put(2.50, 0, 2.42), RUBBER, rot=(-18, 0, 0))  # sun blind, rolled up


# ---- checks ----
def tree(*assets):
    """One BVH of the meshes, with (asset, slot) of every triangle."""
    bm, names = bmesh.new(), []
    for a, matrix in assets:
        one = a.bm.copy()
        bmesh.ops.triangulate(one, faces=one.faces)
        vs = {v: bm.verts.new(matrix @ v.co) for v in one.verts}
        for f in one.faces:
            try:
                g = bm.faces.new([vs[v] for v in (f.verts if matrix.determinant() > 0 else reversed(f.verts))])
            except ValueError:
                continue
            g.index = len(names)
            names.append((a.name, a.slots[f.material_index]))
        one.free()
    bm.normal_update()
    return BVHTree.FromBMesh(bm), names


def clear(t, p, q):
    p, q = Vector(put(*p)), Vector(put(*q))
    hit = t.ray_cast(p, (q - p).normalized(), (q - p).length)
    return hit[0] is None


def seen_from(t, names, eyes, rays=4000):
    """Backs of faces (Unreal does not draw them) and holes seen from `eyes`: {(what, slot, place): times}."""
    out = {}
    for eye in eyes:
        start = Vector(put(*eye))
        for k in range(rays):  # directions spread evenly over the sphere
            z = 1 - 2 * (k + 0.5) / rays
            a = math.pi * (1 + 5 ** 0.5) * k
            d = Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
            p, through = start, False
            for _ in range(20):
                at, n, i, _far = t.ray_cast(p, d)
                if at is None:
                    if not through:
                        reach = min((1.15 / max(abs(d.x), 1e-6), (3.0 if d.z > 0 else -0.35 + start.z) / max(abs(d.z), 1e-6), 9))
                        key = ('hole', '', tuple(round(x, 2) for x in (-(start + d * reach).y, -(start + d * reach).x, (start + d * reach).z)))
                        out[key] = out.get(key, 0) + 1
                    break
                if names[i][1] == CLEAR:
                    p, through = at + d * 1e-4, True
                    continue
                if not through and n.dot(d) > 0.02:
                    if any(m.dot(d) < 0 for _at, m, _i, _far in t.find_nearest_range(at, 1e-4)):
                        break  # a face that looks both ways is two in the same place
                    key = ('back', names[i], tuple(round(x, 1) for x in (-at.y, -at.x, at.z)))
                    out[key] = out.get(key, 0) + 1
                break
    return out
