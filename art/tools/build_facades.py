"""The facade kit of art/ASSETS.md (A4): the 1950s-70s blocks of Santa Rita.

    blender --background --python art/tools/build_facades.py      (or plain Python with bpy)

Grid (contract): floor 3.0 m, ground floor 4.0 m, wall plane at y = 0, pivot at the bottom-left corner seen from the
street, bay towards +X, street side -Y. Every piece uses only the trim sheet M_Facade_Trim; the wall behind is the
city's own (plaster or brick of the building), so there is no wall in the window and balcony pieces.

References looked at: photos of via Tripoli (Wikimedia Commons, "Torino v. Tripoli") and of a street of the same kind
of blocks near the Lingotto railway (Panoramax, 45.0521 N 7.6754 E): plain openings with pale frames, roller shutters
half down, concrete balcony slabs with thin railings (vertical bars or a row of diamonds), stone-clad ground floor.
Invented details: all the exact measures inside the bay, the height of the shutters, the shop front and the entrance.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)
import nt_art as nt  # noqa: E402
from build_textures import TRIM  # noqa: E402
from nt_art import Asset  # noqa: E402

M = 'M_Facade_Trim'


class Piece(Asset):
    def __init__(self, name, budget):
        super().__init__(name, 'Facades', budget, collision=False)

    def b(self, x0, x1, z0, z1, out, back, strip, bevel=0.0):
        """Box from x0 to x1, z0 to z1, sticking out of the wall from `back` to `out` metres."""
        return self.box((x1 - x0, out - back, z1 - z0), ((x0 + x1) / 2, -(out + back) / 2, (z0 + z1) / 2), M,
                        bevel=bevel, strip=TRIM[strip])

    def pane(self, x0, x1, z0, z1, out, strip):
        lo, hi = TRIM[strip]
        if strip == 'shutter':  # 5 cm slats at real size: whole strips one above the other
            z = z1
            while z > z0 + 1e-4:
                d = min(0.5, z - z0)
                self.quad([(x0, -out, z - d), (x1, -out, z - d), (x1, -out, z), (x0, -out, z)], M,
                          uvs=[(x0, hi - d), (x1, hi - d), (x1, hi), (x0, hi)])
                z -= d
            return self
        lo, hi = lo + 0.02, hi - 0.02
        return self.quad([(x0, -out, z0), (x1, -out, z0), (x1, -out, z1), (x0, -out, z1)], M,
                         uvs=[(x0, lo), (x1, lo), (x1, hi), (x0, hi)])

    def opening(self, x0, x1, z0, z1, shutter, sill=True, mullions=1):
        """Glass, pale frame, roller shutter down by `shutter` metres in its guides, stone sill."""
        f = 0.055
        self.pane(x0, x1, z0, z1, 0.012, 'glass')
        for a, c in ((x0 - 0.05, x0 + 0.01), (x1 - 0.01, x1 + 0.05)):
            self.b(a, c, z0, z1 - 0.01, 0.05, 0, 'frame')
        self.b(x0 - 0.05, x1 + 0.05, z1 - 0.01, z1 + 0.05, 0.05, 0, 'frame')
        for k in range(mullions + 2):  # the leaves of the window
            c = x0 + (x1 - x0) * k / (mullions + 1)
            w = f if 0 < k <= mullions else f * 0.7
            self.b(max(x0, c - w / 2), min(x1, c + w / 2), z0 + 0.06, z1 - shutter, 0.03, 0, 'frame')
        self.b(x0, x1, z0, z0 + 0.06, 0.03, 0, 'frame')
        if shutter:
            self.pane(x0 + 0.01, x1 - 0.01, z1 - shutter, z1, 0.04, 'shutter')
            self.b(x0 + 0.01, x1 - 0.01, z1 - shutter - 0.035, z1 - shutter, 0.045, 0.012, 'frame')
        if sill:
            self.b(x0 - 0.10, x1 + 0.10, z0 - 0.05, z0, 0.11, 0, 'slab', bevel=0.008)
        return self


def window(name='SM_Facade_Window_Shutter', shutter=0.62):
    p = Piece(name, 2000)
    return p.opening(0.23, 1.27, 0.95, 2.45, shutter)


def balcony(name='SM_Facade_FrenchWindow_Balcony', railing='bars', shutter=0.85):
    """French window with a balcony; railing: 'bars' (dark, a row of diamonds on top), 'lattice' (white, big diamonds with
    a ring, as in the street photo) or 'parapet' (concrete frame with upright slabs, as in via Tripoli)."""
    p = Piece(name, 5000)
    p.opening(0.95, 2.05, 0.06, 2.45, shutter, sill=False)
    depth, w = 1.10, 3.0
    p.b(0.06, w - 0.06, -0.12, 0.05, depth, 0, 'slab', bevel=0.012)
    p.b(0.06, w - 0.06, -0.16, -0.12, depth - 0.02, depth - 0.10, 'slab')  # drip edge
    x0, x1, y = 0.10, w - 0.10, depth - 0.05
    if railing == 'parapet':
        for z0, z1 in ((0.05, 0.17), (0.90, 1.02)):  # frame
            p.b(x0 - 0.02, x1 + 0.02, z0, z1, y + 0.05, y - 0.05, 'slab', bevel=0.008)
            for x in (x0, x1):
                p.b(x - 0.02, x + 0.05 if x == x0 else x + 0.02, z0, z1, y, 0, 'slab')
        for x in (x0 + 0.02, 1.5, x1 - 0.02):
            p.b(x - 0.05, x + 0.05, 0.17, 0.90, y + 0.045, y - 0.045, 'slab')
        for k in range(15):
            x = x0 + 0.17 + (x1 - x0 - 0.34) * k / 14
            if abs(x - 1.5) > 0.08:
                p.b(x - 0.035, x + 0.035, 0.17, 0.90, y + 0.02, y - 0.02, 'slab')
        for x in (x0, x1):
            for k in range(5):
                o = 0.10 + (y - 0.22) * k / 4
                p.b(x - 0.018, x + 0.018, 0.17, 0.90, o + 0.035, o - 0.035, 'slab')
        return p
    strip = 'frame' if railing == 'lattice' else 'railing'
    for x in (x0, 1.5, x1):
        p.b(x - 0.018, x + 0.018, 0.05, 1.04, y + 0.018, y - 0.018, strip)
    for z in (0.14, 0.86):
        p.b(x0, x1, z, z + 0.022, y + 0.011, y - 0.011, strip)
    p.b(x0 - 0.02, x1 + 0.02, 1.03, 1.065, y + 0.028, y - 0.028, strip, bevel=0.006)

    def diamond(xa, xb, z0, z1, r):
        c, zc = (xa + xb) / 2, (z0 + z1) / 2
        p.tube([(a, -y, z) for a, z in ((xa, zc), (c, z0), (xb, zc), (c, z1))], r, M, seg=4, closed=True, uv='box', strip=TRIM[strip])
    if railing == 'lattice':
        m = 16
        for k in range(m):
            xa, xb = x0 + (x1 - x0) * k / m, x0 + (x1 - x0) * (k + 1) / m
            c = (xa + xb) / 2
            diamond(xa + 0.012, xb - 0.012, 0.36, 0.66, 0.0085)
            p.b(c - 0.007, c + 0.007, 0.16, 0.36, y + 0.007, y - 0.007, strip)
            p.b(c - 0.007, c + 0.007, 0.66, 0.86, y + 0.007, y - 0.007, strip)
            if k and k != m // 2:
                p.b(xa - 0.006, xa + 0.006, 0.16, 0.86, y + 0.006, y - 0.006, strip)
            p.b(xa - 0.005, xa + 0.005, 0.86, 1.03, y + 0.005, y - 0.005, strip)
    else:
        n = 24
        for k in range(1, n):
            if k != n // 2:
                x = x0 + (x1 - x0) * k / n
                p.b(x - 0.007, x + 0.007, 0.16, 0.86, y + 0.007, y - 0.007, strip)
        m = 12
        for k in range(m):
            diamond(x0 + (x1 - x0) * k / m + 0.02, x0 + (x1 - x0) * (k + 1) / m - 0.02, 0.877, 1.013, 0.008)
    for x in (x0, x1):  # the sides
        for z in (0.14, 0.86):
            p.b(x - 0.011, x + 0.011, z, z + 0.022, y, 0, strip)
        p.b(x - 0.026, x + 0.026, 1.03, 1.065, y, 0, strip)
        for k in range(1, 9):
            o = y * k / 9
            p.b(x - 0.007, x + 0.007, 0.16, 1.03, o + 0.007, o - 0.007, strip)
    return p


def variants():
    """The same bays with other shutters and railings: the code mixes them (letters of City/FacadeKit)."""
    return {
        'W1': window('SM_Facade_Window_Closed', 1.42), 'W2': window('SM_Facade_Window_Open', 0.10),
        'W3': window('SM_Facade_Window_Low', 1.05),
        'B1': balcony('SM_Facade_Balcony_Lattice', 'lattice', 0.30), 'B2': balcony('SM_Facade_Balcony_Parapet', 'parapet', 1.40),
    }


def shop():
    p = Piece('SM_Facade_Ground_Shop', 4000)
    w = 4.5
    p.b(0, w, 0, 4.0, 0.03, 0, 'stone')
    for a, c in ((0, 0.28), (w - 0.28, w)):  # stone pillars
        p.b(a, c, 0, 3.36, 0.12, 0, 'stone', bevel=0.01)
    p.b(0.28, w - 0.28, 0, 0.40, 0.09, 0, 'stone', bevel=0.008)  # plinth under the windows
    # sign band 3.4-4.0 m: flat, because the code hangs the shop's board 4-12 cm in front of the wall
    p.b(0, w, 3.40, 3.98, 0.036, 0, 'dark')
    for z0, z1 in ((3.36, 3.42), (3.94, 4.0)):
        p.b(0, w, z0, z1, 0.14, 0, 'dark', bevel=0.01)
    p.b(0.28, w - 0.28, 3.02, 3.40, 0.10, 0, 'frame')  # box of the roller shutter
    p.pane(0.30, w - 0.30, 2.80, 3.02, 0.075, 'shutter')
    p.b(0.30, w - 0.30, 2.76, 2.80, 0.085, 0.03, 'dark')
    # windows left and right, glass door in the middle (recess suggested by the deeper frame)
    d0, d1 = 1.75, 2.75
    for a, c in ((0.28, d0), (d1, w - 0.28)):
        p.pane(a, c, 0.40, 2.80, 0.045, 'glass')
        for x in (a, c - 0.05):
            p.b(x, x + 0.05, 0.46, 2.76, 0.075, 0.03, 'dark')
        p.b(a, c, 0.40, 0.46, 0.075, 0.03, 'dark')
        p.b(a, c, 2.18, 2.22, 0.07, 0.03, 'dark')
    p.b(d0, d1, 0, 0.08, 0.16, 0, 'stone', bevel=0.006)  # door step
    p.b(d0, d1, 0.08, 2.80, 0.032, 0, 'dark')
    p.pane(d0 + 0.10, d1 - 0.10, 0.30, 2.12, 0.036, 'glass')
    p.pane(d0 + 0.10, d1 - 0.10, 2.24, 2.76, 0.036, 'glass')
    p.b(d1 - 0.20, d1 - 0.17, 0.9, 1.5, 0.10, 0.07, 'frame')  # handle
    for z in (0.94, 1.44):
        p.b(d1 - 0.20, d1 - 0.17, z, z + 0.02, 0.08, 0.03, 'frame')
    return p


def entrance():
    p = Piece('SM_Facade_Ground_Entrance', 3000)
    w = 3.0
    p.b(0, w, 0, 4.0, 0.04, 0, 'stone')
    for a, c in ((0.42, 0.62), (2.38, 2.58)):
        p.b(a, c, 0, 2.95, 0.14, 0, 'stone', bevel=0.012)
    p.b(0.30, 2.70, 2.95, 3.10, 0.75, 0, 'slab', bevel=0.015)  # canopy
    p.b(0.45, 2.55, 0, 0.14, 0.45, 0, 'stone', bevel=0.01)  # step
    p.b(0.62, 2.38, 0.14, 2.95, 0.05, 0, 'door')
    for a, c in ((0.70, 1.46), (1.54, 2.30)):  # two leaves: wood and glass
        p.b(a, c, 0.18, 2.28, 0.085, 0.04, 'door', bevel=0.008)
        p.pane(a + 0.13, c - 0.13, 0.78, 2.14, 0.09, 'glass')
        for k in range(1, 4):  # iron bars in front of the glass
            x = a + 0.13 + (c - a - 0.26) * k / 4
            p.b(x - 0.008, x + 0.008, 0.78, 2.14, 0.115, 0.10, 'railing')
        p.b(a + 0.13, c - 0.13, 0.28, 0.66, 0.095, 0.08, 'door', bevel=0.006)
    p.pane(0.70, 2.30, 2.38, 2.88, 0.055, 'glass')
    p.b(1.40, 1.43, 1.0, 1.35, 0.14, 0.11, 'frame')
    p.b(1.57, 1.60, 1.0, 1.35, 0.14, 0.11, 'frame')
    p.b(2.68, 2.84, 1.25, 1.65, 0.06, 0.03, 'frame', bevel=0.006)  # intercom
    for k in range(5):
        p.b(2.71, 2.81, 1.30 + 0.065 * k, 1.33 + 0.065 * k, 0.066, 0.05, 'dark')
    return p


def preview(pieces):
    """A sample building, five floors: the wall is only for the render."""
    wall = Asset('Sample_Wall', 'none', 10 ** 6, collision=False)
    width, floors = 18.0, 5
    wall.box((width, 0.3, 4.0 + 3.0 * floors + 0.2), (width / 2, 0.15, (4.2 + 3.0 * floors) / 2), 'M_Plaster_Ochre')
    wall.box((width + 0.8, 1.0, 0.18), (width / 2, -0.2, 4.0 + 3.0 * floors + 0.2), 'M_Concrete_Stadium')
    wall.box((40, 4.0, 0.15), (width / 2, -2.0, -0.075), 'M_Asphalt_Sidewalk')
    wall.box((40, 12.0, 0.02), (width / 2, -10.0, -0.15), 'M_Asphalt_City')
    wall.place()
    wide = {'W': 1.5, 'B': 3.0, 'S': 4.5, 'E': 3.0}
    x = 0
    for c in 'SSESW':
        pieces[c].place((x, 0, 0))
        x += wide[c]
    for f in range(floors):
        x = 0
        for k, c in enumerate('WBWWBWWBW'):
            other = {'W': ('', '', '1', '2', '3'), 'B': ('', '1', '2')}[c]
            pick = other[(f * 7 + k * 3) % 5] if c == 'W' else other[k // 3 % 3]
            pieces[c + pick].place((x, 0, 4.0 + 3.0 * f))
            x += wide[c]


def main():
    nt.reset()
    pieces = {k: f().export() for k, f in (('W', window), ('B', balcony), ('S', shop), ('E', entrance))}
    pieces.update({k: v.export() for k, v in variants().items()})
    preview(pieces)
    nt.studio((9, 0, 7.6), (-4, -23, 3.0), 30)
    nt.render(nt.ART / 'renders' / 'A4_Facade.jpg', (1100, 950), 24)
    nt.camera((9.5, 0, 3.4), (13.5, -9.5, 1.7), 30)
    nt.render(nt.ART / 'renders' / 'A4_Facade_Street.jpg', (1200, 850), 24)
    nt.save('Facade_Kit')
    nt.write_qa('A4', pieces.values())


if __name__ == '__main__':
    main()
