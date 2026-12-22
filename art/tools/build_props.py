"""Street furniture and trees of art/ASSETS.md (A2), and the A0 calibration arrow.

    blender --background --python art/tools/build_props.py      (or: python art/tools/build_props.py, with bpy)

Real data: the sizes in the contract (art/ASSETS.md). Invented details: the shapes, drawn from memory of what stands
on Turin's streets (green cast-iron-like benches with wooden slats, green waste bins, dark green poles with an LED head,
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
    a = Asset('SM_Bin_Street', PROPS, 1000)
    g = 'M_Metal_DarkGreen'
    a.lathe([(0.17, 0.0), (0.18, 0.03), (0.06, 0.05), (0.05, 0.14)], (0, 0, 0), g, seg=14)
    a.lathe([(0.0, 0.14), (0.205, 0.14), (0.235, 0.62), (0.245, 0.64), (0.245, 0.66), (0.225, 0.665)], (0, 0, 0), g, seg=20)
    a.cyl(0.225, 0.02, (0, 0, 0.60), 'M_Metal_Black', seg=20)
    for k in range(4):  # posts of the lid, open at the front
        t = math.radians(45 + 90 * k)
        a.box((0.03, 0.03, 0.17), (0.2 * math.cos(t), 0.2 * math.sin(t), 0.74), g)
    a.lathe([(0.25, 0.815), (0.25, 0.835), (0.2, 0.875), (0.08, 0.9), (0.0, 0.9)], (0, 0, 0), g, seg=20)
    a.lathe([(0.0, 0.815), (0.25, 0.815)], (0, 0, 0), g, seg=20)
    a.box((0.16, 0.01, 0.16), (0, -0.228, 0.42), 'M_Paint_White', bevel=0.004)  # the notice on the front
    return a.collide((0.46, 0.46, 0.9), (0, 0, 0.45))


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
    props = [f().export() for f in (bin_street, bench, lamp, stop_pole, shelter)]
    for p, x in zip(props, (-1.6, 0.2, 2.2, 3.6, 7.0)):
        p.place((x, 0, 0))
    nt.studio((3.0, 0, 1.4), (1.2, -9.5, 2.3), 32)
    nt.render(nt.ART / 'renders' / 'A2_Street_Furniture.jpg', (1500, 850), 24)
    nt.camera((0.2, 0, 0.45), (-1.9, -2.7, 1.35), 42)
    nt.render(nt.ART / 'renders' / 'A2_Bench_Bin.jpg', (1100, 750), 24)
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
