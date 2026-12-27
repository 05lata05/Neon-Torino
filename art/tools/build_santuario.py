"""The Santuario di Santa Rita da Cascia (A5), the church that gives the district its name.

    blender --background --python art/tools/build_santuario.py      (or plain Python with bpy)

Real data: footprint 25 x 36 m plus three apses, position and direction of the front (OpenStreetMap, way 111815984);
architect don Giulio Valotti, built 1927-1933, neo-Romanesque, three naves, pointed bell tower 40 m tall (Italian
Wikipedia, "Chiesa di Santa Rita (Torino)"). Shapes from three photos on Wikimedia Commons ("Chiesa Santa
Rita-Torino", "Santa Rita, church tower (Turin)", "Santaritatorino"): bell tower in the middle of the front with the
portal at its foot, two octagonal turrets, clocks on every side, double-arched belfry, four pinnacles, slate spire,
octagonal lantern over the crossing. Heights other than the tower's are measured on the photos against its 40 m.
Invented details: the back and the sides hidden by trees, the number of side windows, every profile and small ornament.
The church is hollow: what is inside is in santuario_inside.py, with its own sources, and is a second mesh with the same pivot.

Pivot: middle of the front at ground level. Front -Y. Position in the city: art/placements.json.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)
from mathutils import Matrix  # noqa: E402

import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

ROUGH, ASHLAR, LIGHT, SLATE = 'M_Stone_Rustic', 'M_Stone_Ashlar', 'M_Stone_Light', 'M_Roof_Slates'
GLASS, DARK, WOOD, IRON = 'M_Glass_Dark', 'M_Rubber_Black', 'M_Wood_Bench', 'M_Metal_Black'


def arc(cx, r, z, n=10, a0=0.0, a1=math.pi):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), z + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


class Church(Asset):
    T = Matrix.Identity(4)

    def _add(self, src, mat, matrix=None, **kw):
        return super()._add(src, mat, self.T if matrix is None else self.T @ matrix, **kw)

    def on(self, x=0, y=0, z=0, turn=0):
        """Following shapes are drawn in a frame at (x, y, z) turned by `turn` degrees around the vertical."""
        self.T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
        return self

    def block(self, x0, x1, y0, y1, z0, z1, mat, bevel=0.0):
        return self.box((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat, bevel=bevel)

    def arcade(self, x0, x1, z0, z1, y, depth, openings, mat):
        """A wall with arched openings that start at its bottom edge; openings: (centre, half width, springing z)."""
        pts = [(x0, z0)]
        for c, r, spring in sorted(openings):
            pts += [(c - r, z0)] + list(reversed(arc(c, r, spring))) + [(c + r, z0)]
        pts += [(x1, z0), (x1, z1), (x0, z1)]
        return self.prism(pts, depth, mat, axis='y', at=(0, y, 0))

    def window(self, c, z0, r, spring, y, trim=0.16, mat=GLASS, out=0.12):
        """Arched window on a wall at y (outside is -y): dark pane and a projecting stone surround."""
        self.prism([(c - r, z0)] + list(reversed(arc(c, r, spring, 8))) + [(c + r, z0)], 0.04, mat, axis='y', at=(0, y - 0.01, 0))
        outer = arc(c, r + trim, spring, 8)
        inner = arc(c, r, spring, 8)
        for i in range(8):
            q = [outer[i], outer[i + 1], inner[i + 1], inner[i]]
            self.prism(q, out + 0.05, LIGHT, axis='y', at=(0, y - out / 2, 0))
        for s in (-1, 1):
            a, b = sorted((c + s * r, c + s * (r + trim)))
            self.block(a, b, y - out, y + 0.05, z0, spring, LIGHT)
        self.block(c - r - trim - 0.08, c + r + trim + 0.08, y - out - 0.08, y + 0.05, z0 - 0.18, z0, LIGHT)
        return self

    def corbels(self, x0, x1, z, y, size=0.22, step=0.55, mat=LIGHT):
        """A row of little blocks under a cornice."""
        n = max(1, round((x1 - x0) / step))
        for i in range(n):
            c = x0 + (x1 - x0) * (i + 0.5) / n
            self.block(c - size / 2, c + size / 2, y - size, y + 0.05, z - size * 1.3, z, mat)

    def roof(self, x0, x1, y0, y1, eave, ridge, along='y', over=0.45, t=0.22, mat=SLATE):
        """Gable roof slabs with the ridge along `along`, plus the gable-end walls are the caller's."""
        if along == 'y':
            c = (x0 + x1) / 2
            w = c - x0
            k = (ridge - eave) / w
            q = [(x0 - over, eave - k * over), (c, ridge), (x1 + over, eave - k * over), (x1 + over, eave - k * over + t),
                 (c, ridge + t), (x0 - over, eave - k * over + t)]
            return self.prism(q, y1 - y0, mat, axis='y', at=(0, (y0 + y1) / 2, 0))
        c = (y0 + y1) / 2
        k = (ridge - eave) / (c - y0)
        q = [(y0 - over, eave - k * over), (c, ridge), (y1 + over, eave - k * over), (y1 + over, eave - k * over + t),
             (c, ridge + t), (y0 - over, eave - k * over + t)]
        return self.prism(q, x1 - x0, mat, axis='x', at=((x0 + x1) / 2, 0, 0))

    def gable(self, x0, x1, eave, ridge, y, depth, mat, z0=0.0):
        return self.prism([(x0, z0), (x1, z0), (x1, eave), ((x0 + x1) / 2, ridge), (x0, eave)], depth, mat, axis='y', at=(0, y, 0))

    def octagon(self, r, z0, z1, mat, r2=None):
        """Eight-sided prism or cone; r is the distance of the flat sides."""
        k = 1 / math.cos(math.pi / 8)
        return self.cyl(r * k, z1 - z0, (0, 0, (z0 + z1) / 2), mat, seg=8, r2=None if r2 is None else r2 * k,
                        rot=(0, 0, 22.5), smooth=False, uv='box')


FLOOR = 0.36  # the church's floor, at the top of the steps
DOOR = (0, 1.45, 3.35)  # centre, half width, springing of the arch of the way in
SIDE, MID, NAVE = (8.6, 2.6, 3.9), (0, 3.6, 6.6), (0, 4.85, 8.0)  # arches of the side apses, of the choir, of the crossing
AISLE = (8.95, 2.4, 4.6)  # from the aisles to the transept
BAYS = [(6.95, 1.0, 5.6), (10.8, 2.05, 5.4), (15.8, 2.05, 5.4), (20.8, 2.05, 5.4)]  # arches between nave and aisles, along y


def half_lathe(a, profile, mat, seg=14):
    """Back half of a surface of revolution: the apses, open towards the church."""
    rows = [[(r * math.cos(math.pi * i / seg), r * math.sin(math.pi * i / seg), z) for i in range(seg + 1)] for r, z in profile]
    a.grid(rows, mat)


H = 3.05  # half side of the tower's shaft
TY = 2.4  # centre of the tower behind the front line


def tower(a):
    # foot: wide piers that lean on the front, stepping back at 5.5 and 13.5 m
    for s in (-1, 1):
        for w, z0, z1, out in ((1.55, 0, 5.6, 1.25), (1.35, 5.6, 13.6, 0.95), (1.15, 13.6, 16.4, 0.60)):
            a.on(0, TY).block(*sorted((s * (H + 0.55), s * (H + 0.55 - w))), -H - out, -H + 1.2, z0, z1, ROUGH, bevel=0.04)
            x = sorted((s * (H + 0.65), s * (H + 0.45 - w)))
            a.block(*x, -H - out - 0.08, -H + 1.0, z1 - 0.12, z1 + 0.14, LIGHT, bevel=0.03)
    a.on(0, TY).arcade(-H + 0.1, H - 0.1, 0, 20.4, 0.125, 2 * H - 0.45, [DOOR], ASHLAR)  # the recessed middle, with the way in
    for k in range(4):
        a.on(0, TY, 0, 90 * k)
        # corner piers of rough stone for the whole shaft
        a.block(-H, -H + 1.15, -H, -H + 1.15, 0 if k in (0, 1) else 10, 30.2, ROUGH, bevel=0.04)
        # tall pair of lancets with a stone lattice
        if k == 0:
            for c in (-0.62, 0.62):
                a.block(c - 0.3, c + 0.3, -H + 0.30, -H + 0.36, 8.6, 17.6, GLASS)
                a.block(c - 0.42, c + 0.42, -H + 0.12, -H + 0.36, 17.55, 18.0, LIGHT)
                for s in (-1, 1):
                    a.block(*sorted((c + s * 0.3, c + s * 0.38)), -H + 0.2, -H + 0.36, 8.6, 17.6, LIGHT)
                for i in range(9):
                    z = 9.1 + i
                    a.prism([(c - 0.3, z), (c, z - 0.5), (c + 0.3, z), (c, z + 0.5)], 0.05, LIGHT, axis='y', at=(0, -H + 0.27, 0))
                    a.prism([(c - 0.17, z), (c, z - 0.29), (c + 0.17, z), (c, z + 0.29)], 0.07, GLASS, axis='y', at=(0, -H + 0.27, 0))
            a.block(-1.1, 1.1, -H + 0.05, -H + 0.36, 8.35, 8.6, LIGHT)
        else:
            for c in (-0.62, 0.62):
                a.window(c, 14.2, 0.28, 17.2, -H + 0.35, trim=0.12)
        # corbelled arches under the clock stage
        a.arcade(-H + 1.0, H - 1.0, 19.9, 20.9, -H + 0.14, 0.5, [(-1.28, 0.5, 19.95), (0, 0.5, 19.95), (1.28, 0.5, 19.95)], LIGHT)
        a.block(-H + 0.8, H - 0.8, -H + 0.02, -H + 1.0, 20.9, 25.0, ROUGH)
        # clock
        ring = 20
        a.prism([(1.42 * math.cos(2 * math.pi * i / ring), 23.0 + 1.42 * math.sin(2 * math.pi * i / ring)) for i in range(ring)],
                0.16, LIGHT, axis='y', at=(0, -H - 0.02, 0))
        n = 28
        dial = [(1.24 * math.cos(2 * math.pi * i / n), 1.24 * math.sin(2 * math.pi * i / n)) for i in range(n)]
        a.quad([(x, -H - 0.115, 23.0 + z) for x, z in dial], 'M_Clock_Face', uvs=[(x * 1.06 + 1.35, z * 1.06 + 1.35) for x, z in dial])
        a.block(-H - 0.06, H + 0.06, -H - 0.12, -H + 0.5, 24.75, 25.0, LIGHT, bevel=0.03)
        # belfry: double arch on a small column, open
        a.arcade(-H + 1.0, H - 1.0, 25.0, 28.9, -H + 0.45, 0.55, [(-0.98, 0.78, 27.4), (0.98, 0.78, 27.4)], LIGHT)
        a.cyl(0.13, 2.1, (0, -H + 0.30, 26.15), LIGHT, seg=10)
        a.block(-0.22, 0.22, -H + 0.1, -H + 0.75, 27.18, 27.42, LIGHT)
        a.block(-H + 1.1, H - 1.1, -H + 0.12, -H + 0.2, 25.55, 25.62, IRON)
        # crown: small blind arches, cornice, parapet
        a.corbels(-H, H, 29.05, -H, size=0.2, step=0.42)
        a.block(-H - 0.05, H + 0.05, -H - 0.12, -H + 0.6, 29.0, 29.2, LIGHT)
        n = 9
        a.arcade(-H - 0.05, H + 0.05, 29.2, 29.95, -H + 0.12, 0.36,
                 [(-H + 0.35 + (2 * H - 0.7) * i / (n - 1), 0.2, 29.55) for i in range(n)], LIGHT)
        a.block(-H, H, -H + 0.32, -H + 0.5, 29.2, 29.95, DARK)
        a.block(-H - 0.22, H + 0.22, -H - 0.22, -H + 0.7, 29.95, 30.25, LIGHT, bevel=0.05)
        a.block(-H + 0.5, H - 0.5, -H + 0.35, -H + 0.7, 30.25, 31.0, LIGHT)
        # pinnacle on the corner
        a.on(0, TY, 0, 90 * k)
        p = -H + 0.42
        a.block(p - 0.5, p + 0.5, p - 0.5, p + 0.5, 30.25, 31.1, LIGHT, bevel=0.05)
        a.block(p - 0.34, p + 0.34, p - 0.34, p + 0.34, 31.1, 31.9, LIGHT, bevel=0.04)
        a.block(p - 0.42, p + 0.42, p - 0.42, p + 0.42, 31.9, 32.05, LIGHT, bevel=0.03)
        a.cyl(0.3, 0.75, (p, p, 32.4), LIGHT, seg=4, r2=0.12, rot=(0, 0, 45), smooth=False)
        a.box((0.3, 0.3, 0.3), (p, p, 32.85), LIGHT, bevel=0.06)
    a.on(0, TY).block(-H + 0.6, H - 0.6, -H + 0.6, H - 0.6, 24.6, 25.05, DARK)
    a.block(-H + 0.6, H - 0.6, -H + 0.6, H - 0.6, 28.8, 30.6, DARK)
    for x in (-0.95, 0.95):  # bells
        a.lathe([(0.62, 25.9), (0.55, 26.1), (0.40, 26.5), (0.36, 26.9), (0.22, 27.1), (0.0, 27.15)], (x, 0, 0), IRON, seg=16)
    a.block(-1.9, 1.9, -0.1, 0.1, 27.1, 27.3, WOOD)
    # spire: eight-sided, slightly flared, with small dormers and a ball
    a.octagon(2.35, 30.6, 31.3, LIGHT)
    a.octagon(2.45, 31.3, 31.9, SLATE, r2=2.05)
    a.octagon(2.05, 31.9, 37.8, SLATE, r2=0.72)
    a.octagon(0.86, 37.75, 37.95, LIGHT)
    a.octagon(0.70, 37.95, 40.0, SLATE, r2=0.10)
    for k in range(4):
        a.on(0, TY, 0, 90 * k)
        a.block(-0.22, 0.22, -1.86, -1.3, 33.0, 33.5, LIGHT)
        a.prism([(-0.3, 33.5), (0.3, 33.5), (0, 33.85)], 0.7, SLATE, axis='y', at=(0, -1.6, 0))
        a.block(-0.13, 0.13, -1.88, -1.8, 33.08, 33.42, DARK)
    a.on(0, TY)
    a.lathe([(0.0, 39.9), (0.2, 40.05), (0.24, 40.2), (0.2, 40.35), (0.0, 40.45)], (0, 0, 0), IRON, seg=12)
    a.cyl(0.045, 1.9, (0, 0, 41.3), IRON, seg=6)
    a.block(-0.5, 0.5, -0.045, 0.045, 41.45, 41.54, IRON)
    for k in range(4):
        a.box((0.5, 0.05, 0.05), (0, 0, 41.5), IRON, rot=(0, 45 * k, 0))
    # octagonal turrets on both sides of the tower
    for s in (-1, 1):
        a.on(s * (H + 1.35), TY - 0.6).octagon(1.28, 0, 15.4, ROUGH)
        a.octagon(1.42, 15.4, 15.65, LIGHT)
        a.octagon(1.15, 15.65, 18.3, ASHLAR)
        a.octagon(1.38, 18.3, 18.6, LIGHT)
        a.octagon(1.45, 18.6, 19.9, SLATE, r2=0.18)
        a.lathe([(0.0, 19.8), (0.16, 19.95), (0.12, 20.15), (0.0, 20.35)], (0, 0, 0), LIGHT, seg=8)
        for k in range(8):
            a.on(s * (H + 1.35), TY - 0.6, 0, 45 * k)
            a.window(0, 16.3, 0.17, 17.5, -1.15, trim=0.07, out=0.05)
        a.on(s * (H + 1.35), TY - 0.6)
        for z in (3.4, 9.2):
            a.block(-0.17, 0.17, -1.31, -1.2, z, z + 1.5, DARK)
            a.block(-0.27, 0.27, -1.34, -1.2, z + 1.5, z + 1.7, LIGHT)


def portal(a):
    """White stone porch: round arch on short columns, gable with a stepped gallery, cross on top."""
    y0, y1 = -3.3, 0.6
    a.on()
    for s in (-1, 1):
        a.block(*sorted((s * 1.75, s * 2.75)), y0, y1, 0, 5.5, LIGHT, bevel=0.04)
        a.block(*sorted((s * 1.68, s * 2.85)), y0 - 0.1, y1, 3.15, 3.4, LIGHT, bevel=0.03)
        a.block(*sorted((s * 1.68, s * 2.9)), y0 - 0.12, y1, 0, 0.5, LIGHT, bevel=0.03)
        for x in (1.58, 1.35):  # clustered columns
            a.cyl(0.13, 2.7, (s * x, y0 + 0.35 + (1.58 - x) * 1.2, 1.75), LIGHT, seg=12)
        a.box((0.75, 0.75, 0.9), (s * 2.35, y0 + 0.4, 6.3), LIGHT, bevel=0.12)  # carved finials on the corners
        a.box((0.5, 0.5, 0.4), (s * 2.35, y0 + 0.4, 6.95), LIGHT, bevel=0.15)
    a.arcade(-1.8, 1.8, 3.2, 5.5, y0 + 0.4, 0.8, [(0, 1.5, 3.35)], LIGHT)
    for r, out in ((1.5, 0.10), (1.72, 0.05)):  # archivolts
        o, i = arc(0, r + 0.2, 3.35, 14), arc(0, r, 3.35, 14)
        for k in range(14):
            a.prism([o[k], o[k + 1], i[k + 1], i[k]], 0.2, LIGHT, axis='y', at=(0, y0 - out, 0))
    k = 2.35 / 3.0
    a.prism([(-3.0, 5.5), (3.0, 5.5), (0, 5.5 + 2.35)], 0.25, DARK, axis='y', at=(0, y0 + 0.55, 0))
    for s in (-1, 1):  # raking cornices
        a.prism([(s * 3.15, 5.45), (0, 5.45 + 3.15 * k + 0.05), (0, 5.45 + 3.15 * k + 0.5), (s * 3.15, 5.9)], y1 - y0 + 0.3, LIGHT,
                axis='y', at=(0, (y0 + y1) / 2 - 0.15, 0))
    a.block(-2.95, 2.95, y0 - 0.12, y0 + 0.7, 5.35, 5.6, LIGHT, bevel=0.03)
    for x in (-1.8, -0.9, 0, 0.9, 1.8):  # little columns of the gallery, taller in the middle
        top = 5.6 + (3.0 - abs(x)) * k - 0.35
        a.cyl(0.09, top - 5.6, (x, y0 + 0.12, (top + 5.6) / 2), LIGHT, seg=8)
        a.block(x - 0.16, x + 0.16, y0 - 0.04, y0 + 0.28, top - 0.12, top + 0.05, LIGHT)
    # cross
    a.block(-0.16, 0.16, y0 - 0.1, y0 + 0.2, 7.9, 9.9, LIGHT)
    a.block(-0.7, 0.7, y0 - 0.1, y0 + 0.2, 8.95, 9.25, LIGHT)
    for x, z in ((-0.7, 9.1), (0.7, 9.1), (0, 9.95)):
        a.block(x - 0.2, x + 0.2, y0 - 0.13, y0 + 0.23, z - 0.24, z + 0.24, LIGHT)
    # doors and steps
    for s in (-1, 1):  # bronze doors (2003), open
        a.block(*sorted((s * 1.36, s * 1.44)), -0.7, 0.72, 0.38, 3.33, 'M_Metal_Bronze')
        for z in (0.5, 1.9):
            a.block(*sorted((s * 1.33, s * 1.36)), -0.6, 0.62, z, z + 1.25, 'M_Metal_Bronze', bevel=0.012)
    a.block(-1.5, 1.5, -0.84, -0.7, 3.33, 3.45, 'M_Metal_Bronze')
    a.prism([(-1.45, 3.35)] + list(reversed(arc(0, 1.45, 3.35))) , 0.06, 'M_Metal_Black', axis='y', at=(0, -0.78, 0))
    for i in range(3):
        a.block(-3.2 - 0.3 * i, 3.2 + 0.3 * i, y0 - 0.4 - 0.35 * i, 0, 0, 0.36 - 0.12 * i, 'M_Luserna_Stone', bevel=0.01)


def body(a):
    W = 12.5
    a.on()
    # front wall: one broad gable behind the tower
    a.arcade(-9.6, 9.6, 0, 12.4, 2.1, 0.7, [DOOR], ASHLAR)
    a.prism([(-9.6, 12.4), (9.6, 12.4), (0, 16.9)], 0.7, ASHLAR, axis='y', at=(0, 2.1, 0))
    for s in (-1, 1):
        # stone coping stepping down along the slope
        for i in range(7):
            x0, x1 = 3.6 + 0.86 * i, 3.6 + 0.86 * (i + 1)
            z = 12.4 + (9.6 - x0) / 9.6 * 4.5
            a.block(*sorted((s * x0, s * x1)), 1.6, 2.6, z - 0.55, z + 0.12, LIGHT, bevel=0.03)
        a.block(*sorted((s * 8.5, s * 9.8)), 1.45, 2.43, 0, 13.0, ROUGH, bevel=0.05)
        a.block(*sorted((s * 9.6, s * 9.8)), 2.3, 3.0, 0, 13.0, ROUGH)
        a.block(*sorted((s * 9.6, s * W)), 2.98, 3.1, 0, 8.4, ASHLAR)
        a.block(*sorted((s * 8.4, s * 9.95)), 1.35, 3.1, 12.9, 13.25, LIGHT, bevel=0.04)
        a.corbels(*sorted((s * 5.6, s * 8.5)), 11.9, 1.75, size=0.24, step=0.6)
        # side doors under a tall round arch of rough stone
        c = s * 6.95
        a.block(c - 0.95, c + 0.95, 1.68, 1.78, 0.2, 7.0, DARK)
        o, i_ = arc(c, 1.55, 7.0, 12), arc(c, 0.95, 7.0, 12)
        for k in range(12):
            a.prism([o[k], o[k + 1], i_[k + 1], i_[k]], 0.4, ROUGH, axis='y', at=(0, 1.62, 0))
        a.prism([(c - 0.95, 7.0)] + list(reversed(arc(c, 0.95, 7.0))), 0.06, DARK, axis='y', at=(0, 1.72, 0))
        a.window(c, 4.2, 0.42, 6.7, 1.68, trim=0.16)
        a.block(c - 0.72, c + 0.72, 1.6, 1.7, 0.2, 2.6, 'M_Metal_Bronze')
        a.block(c - 1.0, c + 1.0, 1.45, 1.75, 2.6, 2.95, LIGHT, bevel=0.03)
        a.block(*sorted((s * 9.7, s * W)), 2.95, 3.1, 0, 8.4, ASHLAR)
    # nave with clerestory, 11 m wide
    n = 5.9
    for s in (-1, 1):
        a.on(s * 5.55, 0, 0, 90)  # along the wall x = y of the church
        a.arcade(2.4, 24.0, 5.0, 14.0, 0, 0.7, BAYS, ASHLAR)
        a.on().block(*sorted((s * 5.2, s * n)), 2.4, 5.95, 0, 5.0, ASHLAR)
    a.gable(-n, n, 14.0, 16.9, 24.0, 0.4, ASHLAR, z0=13.5)
    a.roof(-n, n, 2.2, 26.0, 14.0, 17.0)
    # aisles with sloping roofs, a gabled bay with a window every 5 m
    for s in (-1, 1):
        a.block(*sorted((s * (W - 0.5), s * W)), 3.1, 24.0, 0, 8.4, ASHLAR)
        a.block(*sorted((s * n, s * W)), 2.45, 24.0, 8.15, 8.4, ASHLAR)
        q = [(s * n, 11.3), (s * (W + 0.45), 8.3), (s * (W + 0.45), 8.55), (s * n, 11.55)]
        a.prism(q, 21.2, SLATE, axis='y', at=(0, 13.3, 0))
        a.prism([(s * n, 8.3), (s * W, 8.3), (s * n, 11.35)], 0.5, ASHLAR, axis='y', at=(0, 3.05, 0))
    for side, turn in ((1, 90), (-1, -90)):
        for i in range(4):
            y = 5.8 + 5.0 * i
            # local frame: outside is -y, x along the wall
            a.on(side * W, y, 0, turn)
            a.gable(-1.9, 1.9, 8.6, 10.3, 0.15, 0.7, ASHLAR)
            a.roof(-1.9, 1.9, -0.35, 3.8, 8.6, 10.3, over=0.25, t=0.16)
            for x in (-1.0, 1.0):
                a.window(x, 3.4, 0.5, 6.2, -0.2)
            a.window(0, 8.1, 0.3, 8.6, -0.2, trim=0.1)
            a.on(side * W, y + 2.5, 0, turn)
            a.block(-0.45, 0.45, -0.75, 0.3, 0, 6.8, ROUGH, bevel=0.04)  # buttress
            a.prism([(-0.8, 6.8), (0.35, 6.8), (0.35, 7.9)], 0.95, LIGHT, axis='x', at=(0, 0, 0))
            a.on(side * n, y, 0, turn)
            for x in (-0.9, 0.9):
                a.window(x, 11.9, 0.38, 13.1, 0.0, trim=0.12)
        a.on(side * n, 13.3, 0, turn)
        a.corbels(-10, 10, 13.95, 0.0, size=0.18, step=0.7)
    a.on()
    for s in (-1, 1):
        a.block(*sorted((s * (W - 0.1), s * (W + 0.12))), 3.3, 36.2, 0, 0.9, ROUGH)
        a.block(*sorted((s * 11.95, s * (W + 0.12))), 35.9, 36.2, 0, 0.9, ROUGH)
    # transept, gables on both sides, rose window and three lancets
    left = lambda o: (-o[0], *o[1:])  # noqa: E731
    a.arcade(-W, W, 0, 14.0, 24.3, 0.6, [left(AISLE), NAVE, AISLE], ASHLAR)
    a.arcade(-W, W, 0, 14.0, 33.95, 0.5, [left(SIDE), MID, SIDE], ASHLAR)
    for s in (-1, 1):
        a.block(*sorted((s * (W - 0.5), s * W)), 24.0, 34.2, 0, 14.0, ASHLAR)
    a.roof(-W - 0.2, W + 0.2, 24.0, 34.2, 14.0, 18.0, along='x', over=0.35)
    for side, turn in ((1, 90), (-1, -90)):
        a.on(side * W, 29.1, 0, turn)
        a.gable(-5.1, 5.1, 14.0, 17.95, 0.2, 0.5, ASHLAR, z0=13.8)
        for i in range(9):
            for m in (-1, 1):
                x = m * (0.35 + 0.55 * i)
                z = 17.7 - abs(x) * 0.78
                a.block(x - 0.12, x + 0.12, -0.25, 0.05, z - 0.45, z, LIGHT)
        o = [(1.55 * math.cos(2 * math.pi * i / 24), 12.6 + 1.55 * math.sin(2 * math.pi * i / 24)) for i in range(24)]
        a.prism(o, 0.24, LIGHT, axis='y', at=(0, -0.03, 0))
        a.prism([(x * 0.8, 12.6 + (z - 12.6) * 0.8) for x, z in o], 0.06, GLASS, axis='y', at=(0, -0.15, 0))
        for k in range(8):
            a.box((0.09, 0.08, 1.2), (0.62 * math.sin(k * math.pi / 4), -0.18, 12.6 + 0.62 * math.cos(k * math.pi / 4)), LIGHT, rot=(0, 45 * k, 0))
        for x in (-2.4, 0, 2.4):
            a.window(x, 4.6, 0.55, 8.6, 0.0)
        for x in (-4.65, 4.65):
            a.block(x - 0.45, x + 0.45, -0.35, 0.1, 0, 13.6, ROUGH, bevel=0.04)
    # lantern over the crossing
    a.on(0, 29.1).octagon(5.0, 16.0, 21.2, ASHLAR)
    a.octagon(5.25, 17.6, 17.85, LIGHT)
    a.octagon(5.3, 21.2, 21.55, LIGHT)
    a.octagon(5.75, 21.55, 24.3, SLATE, r2=0.25)
    a.lathe([(0.0, 24.1), (0.3, 24.3), (0.2, 24.6), (0.0, 24.8)], (0, 0, 0), LIGHT, seg=8)
    a.cyl(0.04, 1.6, (0, 0, 25.4), IRON, seg=6)
    a.block(-0.4, 0.4, -0.04, 0.04, 25.6, 25.68, IRON)
    for k in range(8):
        a.on(0, 29.1, 0, 45 * k)
        o = [(1.0 * math.cos(2 * math.pi * i / 18), 19.4 + 1.0 * math.sin(2 * math.pi * i / 18)) for i in range(18)]
        a.prism(o, 0.2, LIGHT, axis='y', at=(0, -5.02, 0))
        a.prism([(x * 0.78, 19.4 + (z - 19.4) * 0.78) for x, z in o], 0.06, GLASS, axis='y', at=(0, -5.13, 0))
        a.corbels(-1.95, 1.95, 21.2, -5.0, size=0.18, step=0.5)
    # choir and three apses
    a.on()
    for s in (-1, 1):
        a.arcade(*sorted((s * 5.4, s * W)), 0, 9.0, 35.1, 1.8, [(s * SIDE[0], *SIDE[1:])], ASHLAR)
    a.arcade(-5.4, 5.4, 0, 13.0, 35.9, 3.4, [MID], ASHLAR)
    a.roof(-5.4, 5.4, 34.0, 37.8, 13.0, 15.6)
    a.gable(-5.4, 5.4, 13.0, 15.6, 37.5, 0.3, ASHLAR, z0=12.5)
    for s in (-1, 1):
        a.prism([(s * 5.4, 11.0), (s * (W + 0.3), 8.9), (s * (W + 0.3), 9.15), (s * 5.4, 11.25)], 2.3, SLATE, axis='y', at=(0, 35.2, 0))
    for x, y, r, h in ((0, 37.6, 4.1, 10.5), (-8.6, 36.0, 3.3, 7.0), (8.6, 36.0, 3.3, 7.0)):
        a.on(x, y)
        half_lathe(a, [(r, 0.0), (r, h)], ASHLAR)
        half_lathe(a, [(r + 0.12, 0.0), (r + 0.12, 0.9), (r, 0.9)], ROUGH)
        half_lathe(a, [(r + 0.02, h - 0.35), (r + 0.25, h - 0.2), (r + 0.25, h + 0.02)], LIGHT)
        half_lathe(a, [(r + 0.35, h), (0.05, h + r * 0.62)], SLATE)
        for t in (-55, 0, 55):
            a.on(x, y, 0, 180 + t)
            a.window(0, h * 0.35, 0.42, h * 0.35 + 2.4, -r + 0.03, trim=0.14)
    a.on()


def collision(a):
    def hard(x0, x1, y0, y1, z0, z1, both=True):
        for s in (-1, 1) if both else (1,):
            u, v = sorted((s * x0, s * x1))
            a.collide((v - u, y1 - y0, z1 - z0), ((u + v) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for i in range(3):  # steps
        k = 3.2 + 0.3 * i
        hard(-k, k, -3.7 - 0.35 * i, -0.3, -0.3, FLOOR - 0.12 * i, both=False)
    hard(-12.5, 12.5, -0.3, 36.0, -0.3, FLOOR, both=False)
    hard(-4.1, 4.1, 36.0, 41.7, -0.3, FLOOR, both=False)
    hard(5.3, 11.9, 36.0, 39.3, -0.3, FLOOR)
    hard(1.45, 3.7, -1.1, 5.45, 0, 31)           # foot of the tower, both sides of the way in, and what stands over it
    hard(-3.7, 3.7, -1.1, 5.45, 4.85, 31, both=False)
    hard(1.6, 2.9, -3.45, -1.1, 0, 6)            # porch
    hard(-2.9, 2.9, -3.45, -1.1, 4.9, 8, both=False)
    hard(3.1, 9.8, 1.4, 2.45, 0, 13)             # front
    hard(5.2, 5.9, 2.45, 5.95, 0, 13)
    hard(9.6, 12.5, 2.9, 3.1, 0, 8.4)
    hard(12.0, 12.62, 2.9, 36.0, 0, 13)          # sides
    hard(5.0, 6.45, 24.0, 24.6, 0, 13)           # from the nave to the transept
    hard(11.35, 12.0, 24.0, 24.6, 0, 13)
    hard(3.6, 6.0, 33.7, 36.0, 0, 9)             # choir
    hard(3.6, 5.4, 36.0, 37.6, 0, 13)
    hard(11.2, 12.0, 33.7, 36.0, 0, 9)
    hard(-12.5, 12.5, 2.45, 36.0, 14.0, 16.5, both=False)
    for cx, cy, r, h in ((0, 37.6, 3.6, 10), (8.6, 36.0, 2.6, 7), (-8.6, 36.0, 2.6, 7)):
        n = 8
        for i in range(n):  # the round walls of the apses, piece by piece
            u, v = math.pi * i / n, math.pi * (i + 1) / n
            a.collide_hull([(cx + q * math.cos(w), cy + q * math.sin(w), z) for q in (r, r + 0.6) for w in (u, v) for z in (0, h)])


def main():
    nt.reset()
    a = Church('SM_Santuario_SantaRita', 'Landmarks', 60000)
    body(a)
    tower(a)
    portal(a)
    a.on()
    collision(a)
    import santuario_inside as inside
    b = inside.build()
    print('  ', b.name, sum(len(f.verts) - 2 for f in b.bm.faces), 'triangles,', len(b.ucx), 'collision shapes')
    inside.check([a, b])
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []  # draft: small pictures, nothing written; or the views to draw
    draft = 'draft' in args
    if not draft:
        a.export()
        b.export()
        inside.placement()
    a.place()
    b.place()
    g = Asset('Sample_Ground', 'none', 10 ** 6, collision=False)
    g.box((120, 120, 0.1), (0, 0, -0.06), 'M_Asphalt_Sidewalk')
    g.place()
    inside.pictures([v for v in args if v != 'draft'], draft)
    if draft:
        return
    nt.studio((1, 10, 16.5), (31, -47, 1.7), 34, sun=(48, 0, 48))
    nt.render(nt.ART / 'renders' / 'A5_Santuario.jpg', (1000, 1100), 24)
    nt.camera((0, 0, 15), (6, -30, 1.7), 26)
    nt.render(nt.ART / 'renders' / 'A5_Santuario_Front.jpg', (900, 1100), 24)
    nt.camera((0, 24, 10), (-48, 62, 26), 40)
    nt.render(nt.ART / 'renders' / 'A5_Santuario_Back.jpg', (1000, 800), 16)
    nt.save('Santuario_SantaRita')
    nt.write_qa('A5_Santuario', [a, b])


if __name__ == '__main__':
    main()
