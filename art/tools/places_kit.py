"""Shared by build_schools.py, build_gardens.py and build_sport.py: the data of the study, the axes of a place, its fence, gates,
paths and trees, and what goes in art/placements.json. Species of the trees and design of the fences are invented."""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402

import nt_art as nt  # noqa: E402
from build_circolo_stampa import fence  # noqa: E402
from build_piazza_armi import inside, ribbon, seg_dist  # noqa: E402

DATA = json.loads((nt.ART / 'refs' / 'Santa_Rita_Places' / 'places.json').read_text(encoding='utf-8'))
PAVING = 'M_Paving_Blocks'
# kind of tree by radius of the crown on the aerial photo: names and the crown radius of the model at scale 1
TREES = ((2.7, (('SM_Tree_Prunus_A', 2.6), ('SM_Tree_Acer_B', 3.2))), (4.0, (('SM_Tree_Acer_A', 4.0), ('SM_Tree_Tilia_A', 4.0))),
         (99, (('SM_Tree_Tilia_A', 4.0), ('SM_Tree_Platanus_A', 5.5), ('SM_Tree_Celtis_A', 5.0))))


def edge_dist(p, ring):
    return min(seg_dist(p, a, b) for a, b in zip(ring, ring[1:] + ring[:1]))


class Frame:
    """Axes of a place: u along the longest direction of the walls of its first building (or of its outline), v to its right."""

    def __init__(self, ring):
        turns = {}
        for a, b in zip(ring, ring[1:] + ring[:1]):
            t = math.atan2(b[1] - a[1], b[0] - a[0]) % (math.pi / 2)
            d = math.dist(a, b)
            k = turns.setdefault(round(math.degrees(t)), [0, 0])
            k[0] += d
            k[1] += t * d
        best = max(turns.values(), key=lambda k: k[0])
        t = best[1] / best[0]
        self.c, self.s = math.cos(t), math.sin(t)
        q = [(x * self.c + y * self.s, -x * self.s + y * self.c) for x, y in ring]
        u0, v0 = min(p[0] for p in q), min(p[1] for p in q)
        self.o = (u0 * self.c - v0 * self.s, u0 * self.s + v0 * self.c)
        self.front = (-self.s, self.c)

    def xy(self, p):
        """Game [east, south] -> the model's (x, y)."""
        dx, dy = p[0] - self.o[0], p[1] - self.o[1]
        return dx * self.c + dy * self.s, dx * self.s - dy * self.c

    def world(self, x, y):
        return round(self.o[0] + x * self.c + y * self.s, 2), round(self.o[1] + x * self.s - y * self.c, 2)

    def heading(self, dx, dy):
        """Degrees from east towards south of a direction of the model."""
        return round(math.degrees(math.atan2(dx * self.s - dy * self.c, dx * self.c + dy * self.s)) % 360, 1)


def runs(ring, blocked, step=0.5):
    """The stretches of a closed line that are not `blocked`."""
    out = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        d = math.dist(a, b)
        n = max(1, int(d / step))
        at = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
        start = None
        for i, p in enumerate(at):
            if not blocked(p) and start is None:
                start = p
            if (blocked(p) or i == n) and start is not None:
                end = p if not blocked(p) else at[i - 1]
                if math.dist(start, end) > 1.0:
                    out.append((start, end))
                start = None
    return out


def way_out(a, ring, start, solid, width=2.4, mapped=()):
    """A paved path from `start` to the nearest point of the outline that is reached in a straight line; returns the gate."""
    if not inside(start, ring) or edge_dist(start, ring) < 2.5:
        return start  # the door is on the street
    points = []
    for p, q in zip(ring, ring[1:] + ring[:1]):
        d = math.dist(p, q)
        for i in range(1, int(d / 1.5)):
            t = i * 1.5 / d
            if 2 < d * t < d - 2:
                points.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))

    def clear(p):
        n = int(math.dist(p, start) / 0.5) + 1
        return not any(solid((start[0] + (p[0] - start[0]) * i / n, start[1] + (p[1] - start[1]) * i / n), 1.0) for i in range(1, n + 1))
    order = sorted(points, key=lambda p: math.dist(p, start) - (12 if any(math.dist(p, m) < 2 for m in mapped) else 0))
    gate = next((p for p in order if clear(p)), None)
    if gate and a:
        d = math.dist(gate, start) or 1
        far = (gate[0] + (gate[0] - start[0]) / d * 1.0, gate[1] + (gate[1] - start[1]) / d * 1.0)
        ribbon(a, [start, far], width, 0.03, PAVING)
    return gate


def fences(a, ring, gates, solid, h=2.1, gap=2.6):
    for p, q in runs(ring, lambda p: solid(p, 0.35)):
        near = [g for g in gates if seg_dist(g, p, q) < 0.6 and min(math.dist(g, p), math.dist(g, q)) > gap / 2 + 0.2]
        fence(a, [p, q], near, h=h, screen=0, closed=False, gap=gap)


def trees(place, frame, solid, seed=5, conifer=0.0, near=2.4, ring=None):
    """Instances of trees where the study has them. The crowns hide the trunks in the photo: one that falls on what is `solid`
    is moved to the nearest free place within `near` metres, or left out. ring: the zone where the map's own trees are not planted (`instead`): outside it they stay."""
    rnd, out, taken = random.Random(seed), {}, []
    theirs = [p for _i, p, t in place['things'] if t.get('natural') == 'tree' and ring and not inside(p, ring)]
    for e, s, r in place['trees']:
        p = frame.xy((e, s))
        if any(math.dist((e, s), q) < 2.5 for q in theirs):
            continue
        gap = 1.3 + min(r, 5) * 0.35
        gap = min(gap, 2.0) if near > 1 else gap
        spots = [p] + [(p[0] + d * math.cos(k * math.pi / 6), p[1] + d * math.sin(k * math.pi / 6)) for d in (0.6, 1.2, 1.8, 2.4) if d <= near for k in range(12)]
        p = next((q for q in spots if not solid(q, gap if q is p else 0.7) and all(math.dist(q, t) > 2.4 for t in taken)), None)
        if p is None:
            continue
        e, s = frame.world(*p)
        taken.append(p)
        name, full = rnd.choice(next(k for lim, k in TREES if r < lim))
        if rnd.random() < conifer:
            name, full = 'SM_Tree_Cedrus_A', 4.0
        k = max(0.6, min(1.15, r / full * rnd.uniform(0.92, 1.08)))
        out.setdefault(name, []).append([round(e, 2), round(s, 2), round(rnd.uniform(0, 360), 1), round(k, 2)])
    return out, taken


def shrink(ring, by=3.2):
    """The outline moved inwards, so that the trees of the street next to it stay where the map has them."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    k, out = (1 if area > 0 else -1), []
    for i, p in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]
        d0, d1 = math.dist(a, p) or 1, math.dist(p, b) or 1
        n0, n1 = (-(p[1] - a[1]) / d0 * k, (p[0] - a[0]) / d0 * k), (-(b[1] - p[1]) / d1 * k, (b[0] - p[0]) / d1 * k)
        m = (n0[0] + n1[0], n0[1] + n1[1])
        q = max(0.5, 1 + n0[0] * n1[0] + n0[1] * n1[1])
        out.append([round(p[0] + m[0] / q * by, 2), round(p[1] + m[1] / q * by, 2)])
    return out


def write(rows):
    """rows: {asset: (landmark, props or None)}. One script at a time may write."""
    path = nt.ART / 'placements.json'
    old = json.loads(path.read_text(encoding='utf-8'))
    for name, (landmark, props) in rows.items():
        if landmark:
            old['landmarks'][name] = landmark
        if props:
            old['props'][name] = props
    path.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


def lit(f, lamps, most):
    """The lamps of a building as rows of `lights`: the `most` important ones always shine, the others (sixth number: 1)
    only when the player is near, from the fixed number of lights of City/StreetScene."""
    rows = sorted(lamps, key=lambda q: q[5] if len(q) > 5 else 0)
    return [[*f.world(q[0], q[1]), round(q[2], 2), q[3], q[4]] + ([1] if i >= most else []) for i, q in enumerate(rows)]


def light_scene(lamps, below=-0.02):
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, 35), ground=False)
    bpy.ops.mesh.primitive_plane_add(size=500, location=(0, 0, below))
    for x, y, z, cd, _reach in lamps:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size = cd * 0.7, 0.3
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)


__all__ = ['DATA', 'Frame', 'edge_dist', 'fences', 'inside', 'light_scene', 'lit', 'ribbon', 'runs', 'seg_dist', 'shrink', 'trees', 'way_out', 'write']
