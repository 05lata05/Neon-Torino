"""Organic shapes for Blender out of signed distances: simple solids that melt into each other, turned into a mesh.

A shape is a function of an array of points (N, 3) that gives the distance from the surface, negative inside. `mesh()`
samples it on a grid (surface nets), pulls the vertices onto the surface and thins the triangles where it is flat.
Written from scratch; the ideas (distance of an ellipsoid, smooth union) are textbook ones.
"""
import bmesh
import bpy
import numpy as np


def ell(c, r):
    c, r = np.array(c, float), np.array(r, float)

    def f(p):
        q = (p - c) / r
        a = np.linalg.norm(q, axis=1)
        b = np.linalg.norm(q / r, axis=1)
        return a * (a - 1) / np.maximum(b, 1e-9)
    return f


def bone(a, b, ra, rb, flat=(1, 1, 1)):
    """A tapered capsule from a to b; flat: stretch of the section along the axes."""
    a, b, s = np.array(a, float), np.array(b, float), np.array(flat, float)

    def f(p):
        q, d = (p - a) / s, (b - a) / s
        h = np.clip(q @ d / max(d @ d, 1e-12), 0, 1)
        return (np.linalg.norm(q - h[:, None] * d, axis=1) - (ra + (rb - ra) * h)) * s.min()
    return f


def chain(points, radii, flat=(1, 1, 1), k=0.004):
    return melt(k, *[bone(points[i], points[i + 1], radii[i], radii[i + 1], flat) for i in range(len(points) - 1)])


def column(rows, power=2.4):
    """A skin through horizontal rings (centre x, centre y, half width, half depth, z), rising."""
    t = np.array(rows, float)
    z = t[:, 4]
    fine = np.linspace(z[0], z[-1], 160)
    # monotone-ish smoothing of the straight interpolation
    kernel = np.hanning(15)
    kernel /= kernel.sum()
    cols = []
    for i in range(4):
        v = np.interp(fine, z, t[:, i])
        cols.append(np.convolve(np.pad(v, 7, mode='edge'), kernel, mode='valid'))

    def f(p):
        cx, cy, rx, ry = (np.interp(p[:, 2], fine, c) for c in cols)
        q = (np.abs((p[:, 0] - cx) / rx) ** power + np.abs((p[:, 1] - cy) / ry) ** power) ** (1 / power)
        side = (q - 1) * np.minimum(rx, ry)
        ends = np.maximum(z[0] - p[:, 2], p[:, 2] - z[-1])
        return hard_max(side, ends, 0.012)
    return f


def hard_max(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k / 4


def soft_min(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def melt(k, *shapes):
    def f(p):
        d = shapes[0](p)
        for s in shapes[1:]:
            d = soft_min(d, s(p), k)
        return d
    return f


def carve(base, k, *holes):
    def f(p):
        d = base(p)
        for h in holes:
            d = hard_max(d, -h(p), k)
        return d
    return f


def both(a, b, k=0.003):
    return lambda p: hard_max(a(p), b(p), k)


def grow(shape, by):
    return lambda p: shape(p) - by


def mirror(shape):
    """The same on both sides of x = 0."""
    return lambda p: shape(np.column_stack([np.abs(p[:, 0]), p[:, 1:]]))


def half(axis, at, side):
    """Everything on one side of a plane: side 1 keeps what is above `at`."""
    return lambda p: (at - p[:, axis]) * side


def folds(shape, size, where=None, seed=1, scale=(13, 13, 30)):
    """Creases of cloth, `size` metres deep; where: function of the points, 0-1."""
    r = np.random.default_rng(seed)
    waves = [(r.normal(size=3) * np.array(scale) / 1.7, r.uniform(0, 6.28)) for _ in range(5)]

    def f(p):
        n = sum(1 - 2 * np.abs(np.sin(p @ w + a + 0.8 * np.sin(p[:, 2] * 31 + a))) for w, a in waves) / 5
        return shape(p) - size * n * (1 if where is None else where(p))
    return f


def mesh(shape, low, high, step, triangles=None):
    """A bmesh of the surface inside the box low-high."""
    low, high = np.array(low, float), np.array(high, float)
    n = np.ceil((high - low) / step).astype(int) + 1
    axes = [low[i] + step * np.arange(n[i]) for i in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing='ij'), -1).reshape(-1, 3)
    v = np.concatenate([shape(part) for part in np.array_split(grid, max(1, len(grid) // 200000))]).reshape(n)
    for a in range(3):  # closed at the box
        for e in (0, -1):
            ix = [slice(None)] * 3
            ix[a] = e
            v[tuple(ix)] = np.maximum(v[tuple(ix)], step * 0.2)
    total, count = np.zeros(tuple(n - 1) + (3,)), np.zeros(tuple(n - 1))
    corner = np.stack(np.meshgrid(*[np.arange(k - 1) for k in n], indexing='ij'), -1)
    cut = lambda dx, dy, dz: v[dx:n[0] - 1 + dx, dy:n[1] - 1 + dy, dz:n[2] - 1 + dz]  # noqa: E731
    for a in range(3):
        for i in range(4):
            d0 = [0, 0, 0]
            d0[(a + 1) % 3], d0[(a + 2) % 3] = i & 1, i >> 1
            d1 = list(d0)
            d1[a] = 1
            p, q = cut(*d0), cut(*d1)
            on = (p < 0) != (q < 0)
            t = np.where(on, p / np.where(on, p - q, 1), 0)
            at = corner + np.array(d0)
            at = at.astype(float)
            at[..., a] += t
            total += at * on[..., None]
            count += on
    cells = count > 0
    index = -np.ones(cells.shape, int)
    index[cells] = np.arange(cells.sum())
    pts = low + step * total[cells] / count[cells][:, None]
    for _ in range(3):  # onto the surface
        e = step * 0.05
        d = shape(pts)
        g = np.stack([shape(pts + e * np.eye(3)[i]) - d for i in range(3)], 1) / e
        move = -d[:, None] * g / np.maximum((g * g).sum(1), 0.05)[:, None]
        pts = pts + np.clip(move, -step * 0.4, step * 0.4)
    faces = []
    inside = v < 0
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        s0, s1 = [slice(1, -1)] * 3, [slice(1, -1)] * 3
        s0[a], s1[a] = slice(0, -1), slice(1, None)
        p, q = inside[tuple(s0)], inside[tuple(s1)]
        for sign in (True, False):
            w = np.argwhere((p != q) & (p == sign))
            if not len(w):
                continue
            w[:, b] += 1
            w[:, c] += 1
            ring = []
            for db, dc in ((0, 0), (-1, 0), (-1, -1), (0, -1)):
                o = w.copy()
                o[:, b] += db
                o[:, c] += dc
                ring.append(index[o[:, 0], o[:, 1], o[:, 2]])
            f = np.stack(ring, 1)
            faces.append(f if sign else f[:, ::-1])
    faces = np.concatenate(faces)
    faces = faces[(faces >= 0).all(1)]
    me = bpy.data.meshes.new('clay')
    me.from_pydata(pts.tolist(), [], faces.tolist())
    if triangles and 2 * len(faces) > triangles:
        ob = bpy.data.objects.new('clay', me)
        bpy.context.scene.collection.objects.link(ob)
        m = ob.modifiers.new('thin', 'DECIMATE')
        m.ratio = triangles / (2 * len(faces))
        bpy.context.view_layer.update()
        out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        me = out
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return bm
