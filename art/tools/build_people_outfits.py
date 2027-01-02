"""Clothes for the seasons of the realistic people: more bodies SK_Real_<name><L, S or W>.fbx, made from those of build_real_people.py.

    blender --background --factory-startup --python art/tools/build_people_outfits.py -- <art/real_people> [names]

The avatars have one set of clothes each. Here the same person gets, with the same joints (so that they can change while the game runs):
L  long: bare arms and legs become sleeves and trousers, for winter indoors and for spring and autumn
S  summer: long sleeves become short ones, the arms take the colour of the hands
W  winter, outdoors: a padded jacket or a wool coat, a scarf, a woollen hat (see OUTFITS). What the coat hides of the body is left out
Coats, scarves and hats share one material (slot M_Real_Winter_Coat) and one pair of textures, pale: City/PersonMesh gives the colours.
The slot M_Real_<who>_<part> says whose textures a part uses; a variant has only the textures that differ from those of its person.

Invented: all of these clothes. Nothing is taken from elsewhere. Prints the rows of the table of City/PersonMesh.cpp.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_real_people import ADULT, CHILD, export  # noqa: E402

CHILDREN = ('Boy', 'BoyB', 'Girl', 'GirlB')
# jacket: padded, to the hips; coat: wool, to the thighs
OUTFITS = {
    'Man': 'coat scarf', 'ManA02': 'jacket', 'ManA04': 'scarf hat', 'ManA05': 'scarf hat', 'ManA06': 'jacket hat', 'ManA07': 'coat', 'ManA08': 'jacket scarf',
    'ManA10': 'jacket hat', 'ManA12': 'jacket scarf', 'ManA13': 'coat hat', 'ManA14': 'coat scarf hat', 'ManA20': 'jacket',
    'Woman': 'coat scarf', 'WomanA01': 'jacket scarf', 'WomanA04': 'scarf hat', 'WomanA05': 'coat', 'WomanA07': 'coat hat', 'WomanA08': 'jacket hat',
    'WomanA09': 'coat scarf', 'WomanA13': 'jacket scarf', 'WomanB01': 'coat scarf', 'WomanB02': 'coat scarf hat',
    'Boy': 'jacket hat', 'BoyB': 'jacket scarf hat', 'Girl': 'jacket scarf hat', 'GirlB': 'coat'}
# where the sleeves end (and the shorts, and the shoes begin), metres for someone 1.75 m tall; colours of the new cloth (sRGB);
# skin: up to there whatever has the colour of skin becomes cloth too
LONG = {'BoyB': dict(arm=1.165, sleeve=(0.80, 0.79, 0.76), leg=0.56, trousers=(0.33, 0.29, 0.25), shoe=0.115), 'WomanA01': dict(arm=1.20, sleeve=(0.78, 0.45, 0.50)),
        'WomanA08': dict(arm=1.27, skin=1.42, sleeve=(0.20, 0.21, 0.23)), 'WomanA13': dict(arm=1.30, skin=1.42, sleeve=(0.13, 0.13, 0.14))}
SHORT = {'ManA02': 1.19, 'ManA05': 1.19, 'ManA06': 1.19, 'ManA14': 1.19, 'Boy': 1.17, 'Girl': 1.20, 'WomanB02': 1.10}
WRIST = {True: 0.845, False: 0.86}  # child, adult
SIDES, ARM_SIDES = 28, 12


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ a person as arrays: metres, x to their left, y backwards, z up

class Person:
    def __init__(self, folder, name):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(folder / 'SK_Real_{}.fbx'.format(name)))
        body = next(o for o in bpy.data.objects if o.type == 'MESH')
        rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')

        def back(p):
            return (p.y, -p.x, p.z)  # undoes TURN
        mesh = body.data
        self.co = np.array([back(body.matrix_world @ v.co) for v in mesh.vertices])
        self.joints = {b.name: Vector(back(rig.matrix_world @ b.head_local)) for b in rig.data.bones if b.name != 'Root'}
        self.bones = ['Trunk'] + [s + p for s in 'LR' for p in ('_Thigh', '_Shin', '_Arm', '_Forearm')]
        groups = {g.index: self.bones.index(g.name) for g in body.vertex_groups if g.name in self.bones}
        self.w = np.zeros((len(self.co), 9))
        for v in mesh.vertices:
            for g in v.groups:
                if g.group in groups:
                    self.w[v.index, groups[g.group]] = g.weight
        self.w /= np.maximum(self.w.sum(axis=1, keepdims=True), 1e-6)
        self.faces = [list(p.vertices) for p in mesh.polygons]
        uv = mesh.uv_layers[0].data
        self.uvs = [[tuple(uv[i].uv) for i in p.loop_indices] for p in mesh.polygons]
        self.slot = [p.material_index for p in mesh.polygons]
        self.slots = [m.name.split('.')[0] for m in mesh.materials]
        self.child = name in CHILDREN
        self.fit = CHILD if self.child else ADULT
        self.size = self.joints['L_Arm'].z / self.fit['shoulder']

    def of(self, part):
        """The vertices of a slot, as a mask."""
        mask = np.zeros(len(self.co), bool)
        for f, s in zip(self.faces, self.slot):
            if self.slots[s].endswith('_' + part):
                mask[f] = True
        return mask

    def arms(self):
        return self.w[:, [3, 4, 7, 8]].sum(axis=1)

    def add(self, co, w, faces, uvs, slot):
        n = len(self.co)
        if slot not in self.slots:
            self.slots.append(slot)
        self.co = np.r_[self.co, co]
        self.w = np.r_[self.w, w]
        self.faces += [[n + i for i in f] for f in faces]
        self.uvs += uvs
        self.slot += [self.slots.index(slot)] * len(faces)

    def drop(self, gone):
        """Leaves out the faces of which gone(vertices, slot name) is true."""
        keep = [not gone(f, self.slots[s]) for f, s in zip(self.faces, self.slot)]
        for what in ('faces', 'uvs', 'slot'):
            setattr(self, what, [x for x, k in zip(getattr(self, what), keep) if k])

    def save(self, name, out):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        used = sorted({i for f in self.faces for i in f})
        new = {i: k for k, i in enumerate(used)}
        mesh = bpy.data.meshes.new('body')
        mesh.from_pydata(self.co[used].tolist(), [], [[new[i] for i in f] for f in self.faces])
        layer = mesh.uv_layers.new(name='UVMap')
        for p, uv in zip(mesh.polygons, self.uvs):
            for i, at in zip(p.loop_indices, uv):
                layer.data[i].uv = at
        for s in self.slots:
            mesh.materials.append(bpy.data.materials.new(s))
        mesh.polygons.foreach_set('material_index', self.slot)
        mesh.polygons.foreach_set('use_smooth', [True] * len(self.faces))
        mesh.validate()
        body = bpy.data.objects.new('body', mesh)
        bpy.context.scene.collection.objects.link(body)
        w = self.w[used]
        export(body, name, {b: w[:, i] for i, b in enumerate(self.bones)}, self.joints, out)
        # as in build_real_people.py: where a backpack touches
        new, size = self.co[used], self.size
        level = (np.abs(new[:, 2] - (self.fit['shoulder'] - 0.15) * size) < 0.05) & (np.abs(np.abs(new[:, 0]) - 0.09 * size) < 0.03) & (w[:, 0] > 0.5)
        chest = -new[level, 1] * 100
        arm = self.joints['L_Arm']
        return dict(back=round(float(chest.min()), 1), front=round(float(chest.max()), 1), triangles=sum(len(f) - 2 for f in self.faces),
                    side=round(arm.x * 100, 2), fore=round(-arm.y * 100, 2))


# ------------------------------------------------------------------ sleeves painted longer or shorter

def load(path):
    im = bpy.data.images.load(str(path))
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(im.size[1], im.size[0], 4)


def store(px, path):
    im = bpy.data.images.new('out', px.shape[1], px.shape[0])
    im.pixels.foreach_set(np.clip(px, 0, 1).astype(np.float32).ravel())
    im.file_format = 'PNG'
    im.save(filepath=str(path))


def spread(shape, rng, times):
    """Soft noise, -1 to 1."""
    n = rng.normal(size=shape)
    for _ in range(times):
        n = (n + np.roll(n, 1, 0) + np.roll(n, -1, 0) + np.roll(n, 1, 1) + np.roll(n, -1, 1)) / 5
    return n / np.abs(n).max()


def paint(who, px, chosen, pad=3):
    """For the faces of the body of which chosen(vertices): every pixel's height in the body, NaN elsewhere."""
    h, wide = px.shape[:2]
    up, other = np.full((h, wide), np.nan), np.zeros((h, wide), bool)
    for f, uv, s in zip(who.faces, who.uvs, who.slot):
        if not who.slots[s].endswith('_Body'):
            continue
        mine = chosen(f)
        for k in range(1, len(f) - 1):
            a, b, c = (np.array((uv[i][0] % 1 * wide - 0.5, uv[i][1] % 1 * h - 0.5)) for i in (0, k, k + 1))
            d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-6:
                continue
            x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - pad, 0)
            x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + pad + 1
            y, x = np.mgrid[y0:min(y1, h), x0:min(x1, wide)]
            v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d
            t = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d
            inside = (v >= -0.01) & (t >= -0.01) & (v + t <= 1.01)
            if not mine:
                other[y[inside], x[inside]] = True
                continue
            # pixels around the edge too, for the filter: clamped to the triangle
            sides = np.sqrt(abs(d))
            near = (v >= -pad / sides) & (t >= -pad / sides) & (v + t <= 1 + pad / sides) & (inside | np.isnan(up[y, x]))
            z = (1 - v - t) * who.co[f[0], 2] + v * who.co[f[k], 2] + t * who.co[f[k + 1], 2]
            up[y[near], x[near]] = z[near]
    up[other] = np.nan
    return up


def along(who, limb):
    """Mask of the faces' test: all the vertices on the arms (or on the shins and thighs)."""
    if limb == 'arm':
        on = who.arms() > 0.5
    else:
        on = who.w[:, [1, 2, 5, 6]].sum(axis=1) > 0.9
    return lambda f: bool(on[f].all())


def swell(who, limb, low, high, by):
    """Moves the skin between two heights away from the bone, smoothly at the ends."""
    body = who.of('Body') & ((who.arms() > 0.5) if limb == 'arm' else who.w[:, [1, 2, 5, 6]].sum(axis=1) > 0.9)
    z = who.co[:, 2]
    amount = by * smooth(low - 0.005, low + 0.02, z) * (1 - smooth(high - 0.01, high + 0.01, z)) * body
    for left in (1, -1):
        mine = body & (who.co[:, 0] * left > 0)
        for level in np.arange(low - 0.03, high + 0.03, 0.02):
            ring = mine & (np.abs(z - level) <= 0.01)
            wide = mine & (np.abs(z - level) < 0.03)
            if ring.any():
                out = who.co[ring, :2] - (who.co[wide, :2].max(axis=0) + who.co[wide, :2].min(axis=0)) / 2
                out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-4)
                who.co[ring, :2] += out * amount[ring, None]


def skin_of(who, px):
    """The colour of the hands."""
    hand = paint(who, px, along(who, 'arm'), 0)
    return np.median(px[hand < (WRIST[who.child] - 0.05) * who.size][:, :3], axis=0)


def sleeves(who, folder, name, letter):
    px = load(folder / 'T_Real_{}_BodyColor.png'.format(name))
    normal = load(folder / 'T_Real_{}_BodyNormal.png'.format(name))
    rng, k = np.random.default_rng(7), who.size
    row, column = np.mgrid[0:px.shape[0], 0:px.shape[1]]
    weave = 1 + 0.035 * np.where((row + column) % 2, 1, -1) + 0.10 * spread(px.shape[:2], rng, 60)
    up = paint(who, px, along(who, 'arm'))
    wrist = WRIST[who.child] * k

    def cloth(where, colour):
        shade = px[where][:, :3].mean(axis=1)
        shade = 1 + 0.5 * (shade / max(np.median(shade), 0.02) - 1)
        px[where, :3] = np.clip(np.array(colour) * (np.clip(shade, 0.8, 1.15) * weave[where])[:, None], 0, 1)
    if letter == 'L':
        how = LONG[name]
        bare = up < how['arm'] * k
        if 'skin' in how:
            tone = skin_of(who, px)
            bare |= (up < how['skin'] * k) & (px[..., 0] - px[..., 2] > 0.5 * (tone[0] - tone[2])) & (px[..., 0] > 0.4 * tone[0])
        cloth((up > wrist) & bare, how['sleeve'])
        px[(up > wrist) & (up < wrist + 0.008 * k), :3] *= 0.75
        swell(who, 'arm', wrist, how['arm'] * k, 0.007)
        if 'leg' in how:
            legs = paint(who, px, along(who, 'leg'))
            cloth((legs > how['shoe'] * k) & (legs < how['leg'] * k), how['trousers'])
            shoe = legs <= how['shoe'] * k
            px[shoe, :3] = np.array((0.16, 0.17, 0.20)) * weave[shoe][:, None]
            px[legs < 0.022 * k, :3] = 0.75
            swell(who, 'leg', how['shoe'] * k, how['leg'] * k, 0.019)
            swell(who, 'leg', -0.1, how['shoe'] * k, 0.004)
    else:
        hem = SHORT[name] * k
        skin = (up > wrist - 0.05) & (up < hem)
        tone = skin_of(who, px)
        soft = 1 + 0.06 * spread(px.shape[:2], rng, 90) + 0.015 * spread(px.shape[:2], rng, 2)
        px[skin, :3] = tone * soft[skin][:, None]
        px[(up > hem - 0.012) & (up < hem), :3] *= 0.72  # the shadow under the hem
        normal[skin, :3] = (0.5, 0.5, 1)
        store(normal, folder / 'T_Real_{}{}_BodyNormal.png'.format(name, letter))
        swell(who, 'arm', wrist, hem, -0.008)
        swell(who, 'arm', hem, hem + 0.05, 0.004)
    store(px, folder / 'T_Real_{}{}_BodyColor.png'.format(name, letter))
    who.slots = [s.replace('_{}_Body'.format(name), '_{}{}_Body'.format(name, letter)) for s in who.slots]


# ------------------------------------------------------------------ coats, scarves, hats

# the parts of the texture, from below (v): knitted things, sleeves (jacket on the left, coat on the right), coat, jacket
KNIT, SLEEVE, COAT, JACKET = (0.01, 0.19), (0.21, 0.39), (0.41, 0.69), (0.71, 0.99)


def outline(points, centre, angles):
    """How far the convex outline of the points is from the centre, for each angle."""
    p = sorted(map(tuple, points - centre))
    chain = []
    for way in (p, p[::-1]):
        half = []
        for q in way:
            while len(half) > 1 and (half[-1][0] - half[-2][0]) * (q[1] - half[-2][1]) - (half[-1][1] - half[-2][1]) * (q[0] - half[-2][0]) <= 0:
                half.pop()
            half.append(q)
        chain += half[:-1]
    a = np.array(chain)
    b = np.roll(a, -1, 0)
    n = np.c_[b[:, 1] - a[:, 1], a[:, 0] - b[:, 0]]
    far = (n * a).sum(axis=1)
    way = n @ np.array((np.cos(angles), np.sin(angles)))
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.where(way > 1e-9, np.maximum(far, 0)[:, None] / way, 9).min(axis=0)


def rings(points, levels, angles, near=0.02, centre=None):
    """Outlines at some heights: centres and radii; where there are too few points, those of the nearest height that has them."""
    mid, far = np.full((len(levels), 2), np.nan), np.full((len(levels), len(angles)), np.nan)
    for i, z in enumerate(levels):
        p = points[np.abs(points[:, 2] - z) < near][:, :2]
        if len(p) > 5:
            mid[i] = (p.max(axis=0) + p.min(axis=0)) / 2 if centre is None else centre
            far[i] = outline(p, mid[i], angles)
    good = np.nonzero(~np.isnan(mid[:, 0]))[0]
    for i in range(len(levels)):
        j = good[np.abs(good - i).argmin()]
        mid[i], far[i] = mid[j], far[j]
    return mid, far


def soften(a, times=2):
    for _ in range(times):
        a = np.r_[a[:1], (a[:-2] + 2 * a[1:-1] + a[2:]) / 4, a[-1:]]
    return a


def loft(mid, far, levels, angles, u, v, close=False):
    """Vertices, faces and UVs of a tube from below upwards; u: where its width lies in the texture, v of every ring."""
    n = len(angles)
    co = np.array([(mid[i][0] + far[i][k] * np.cos(angles[k]), mid[i][1] + far[i][k] * np.sin(angles[k]), levels[i] if np.ndim(levels[i]) == 0 else levels[i][k])
                   for i in range(len(levels)) for k in range(n)])
    faces, uvs = [], []
    for i in range(len(levels) - 1):
        for k in range(n):
            j = (k + 1) % n
            faces.append([i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k])
            a, b = (u[0] + (u[1] - u[0]) * x / n for x in (k, k + 1))
            uvs.append([(a, v[i]), (b, v[i]), (b, v[i + 1]), (a, v[i + 1])])
    if close:
        for k in range(1, n - 1):
            faces.append([(len(levels) - 1) * n + j for j in (0, k, k + 1)])
            uvs.append([(u[0] + (u[1] - u[0]) * j / n, v[-1]) for j in (0, k, k + 1)])
    return co, faces, uvs


def borrow(who, mask, co):
    """Weights like those of the nearest skin."""
    have, w = who.co[mask], who.w[mask]
    out = np.zeros((len(co), 9))
    for i, p in enumerate(co):
        d = ((have - p) ** 2).sum(axis=1)
        k = np.argpartition(d, 10)[:10]
        s = 1 / (d[k] + 1e-4)
        out[i] = (w[k] * s[:, None]).sum(axis=0) / s.sum()
    return out


SLOT = 'M_Real_Winter_Coat'


def around(n):
    return np.arange(n) * 2 * np.pi / n + np.pi / 2  # from the middle of the back (y backwards): the front is halfway


def neck_of(who, top, angles):
    """An oval round the neck: its middle, its radius at each angle, and how much higher a collar must be at the back to reach the
    nape (the shirt that covered it is gone)."""
    head = who.co[who.of('Head')]
    at = head[np.abs(head[:, 2] - top) < 0.02]
    front = at[np.abs(at[:, 0]) < 0.03, 1].min()
    high = head[(np.abs(head[:, 0]) < 0.03) & (head[:, 1] > front + 0.06 * who.size) & (head[:, 2] > top - 0.06)]
    nape = high[:, 2].min()
    back = high[high[:, 2] < max(nape, top) + 0.025, 1].max()
    wide = min(np.abs(at[:, 0]).max(), 0.066 * who.size)
    deep = min((back - front) / 2, 0.075 * who.size)
    far = 1 / np.sqrt((np.cos(angles) / wide) ** 2 + (np.sin(angles) / deep) ** 2)
    return np.array((0, front + deep)), far, float(np.clip(nape + 0.02 - top, 0, 0.06))


def coat(who, kind):
    k, joint = who.size, who.fit['shoulder'] * who.size
    hip = who.fit['hip'][1] * k
    wool = kind == 'coat'
    hem, top = hip - (0.25 if wool else 0.055 if who.child else 0.035) * k, joint + 0.11 * k
    thick = (0.014 if wool else 0.026) * (0.5 + 0.5 * k)
    body, arms = who.of('Body'), who.arms()
    trunk, angles = who.co[body & (arms < 0.6)], around(SIDES)
    # the trunk, up to the shoulders; then a collar round the neck
    low = np.linspace(hem, joint + 0.02 * k, 26)
    mid, far = rings(trunk, low, angles, 0.03)
    mid[:, 0], mid[:, 1] = 0, soften(mid[:, 1], 12)
    far = np.array([outline(trunk[np.abs(trunk[:, 2] - z) < 0.03][:, :2], m, angles) if (np.abs(trunk[:, 2] - z) < 0.03).sum() > 5 else f for z, m, f in zip(low, mid, far)])
    far = soften(far, 3)
    # a coat falls straight from the hips
    at = np.abs(low - hip).argmin()
    for i in range(at - 1, -1, -1):
        far[i], mid[i] = np.maximum(far[i], far[at] * (1 + 0.10 * (low[at] - low[i]) / 0.3)), mid[at]
    far += (0.019 * k * (1 - smooth(hip, hip + 0.12 * k, low)))[:, None]
    middle, oval, nape = neck_of(who, top, angles)
    high = np.array([joint + 0.06 * k, joint + 0.072 * k, top - 0.012, top])
    nmid = np.tile(middle, (4, 1))
    nfar = oval + np.array([0.040, 0.020, 0.012, 0.016])[:, None] * (0.4 + 0.6 * k)
    # from the shoulders to the collar: a round slope
    at = np.abs(low - joint + 0.05 * k).argmin() + 1
    way = np.array([0.05, 0.12, 0.22, 0.36, 0.52, 0.7, 0.86])[:, None]
    mid, far = mid[:at], far[:at] + thick
    slope = low[at - 1] + (high[0] - low[at - 1]) * (1 - (1 - way[:, 0]) ** 2.4)
    low = np.r_[low[:at], slope]
    mid, far = np.r_[mid, mid[-1:] * (1 - way) + middle * way], np.r_[far, far[-1:] * (1 - way) + nfar[:1] * way]
    levels = np.r_[low, high]
    rise = np.r_[np.zeros(len(low) + 2), 0.2, 1, 1, 1][:, None] * nape * (0.5 + 0.5 * np.sin(angles))
    mid, far = np.r_[mid, nmid], np.r_[far, nfar]
    # the hem and the collar turn inwards
    levels = np.r_[hem + 0.012, levels, top - 0.02]
    mid, far = np.r_[mid[:1], mid, mid[-1:]], np.r_[far[:1] - 0.028, far, far[-1:] - 0.018]
    v0, v1 = COAT if wool else JACKET
    v = v0 + (v1 - v0) * np.clip((levels - hem) / (top - hem), 0, 1)
    co, faces, uvs = loft(mid, far, levels[:, None] + rise, angles, (0, 1), v)
    # the top of the sleeves follows the same slope
    inner, outer = 0.085 * k, np.abs(who.co[body & (arms > 0.5) & (who.co[:, 2] > joint - 0.1 * k), 0]).max() + thick

    chest = who.co[body & (arms < 0.5) & (np.abs(who.co[:, 2] - joint + 0.1 * k) < 0.03), 1]
    half, across = (chest.max() - chest.min()) / 2 + thick, (chest.max() + chest.min()) / 2

    def settle(co):
        t = np.clip((np.abs(co[:, 0]) - inner) / (outer - inner), 0, 1) ** 2.4 + np.clip((np.abs(co[:, 1] - across) - 0.055 * k) / (half - 0.055 * k), 0, 1) ** 2.4
        on = (co[:, 2] > joint - 0.09 * k) & (co[:, 2] < joint + 0.07 * k)
        return np.where(on & (t > 0), np.minimum(co[:, 2], joint + (0.066 - 0.15 * np.minimum(t, 1)) * k), co[:, 2])
    w = borrow(who, body, co)
    share = 1 - smooth(joint - 0.20 * k, joint - 0.06 * k, co[:, 2])  # under the arms the coat belongs to the trunk, then to the legs
    fall, left = 1 - smooth(hip - 0.07 * k, hip + 0.07 * k, co[:, 2]), smooth(-0.08 * k, 0.08 * k, co[:, 0])
    own = np.zeros_like(w)
    fall = fall * (1 if wool else 0.5)
    own[:, 0], own[:, 1], own[:, 5] = 1 - fall, fall * left, fall * (1 - left)
    w = w * (1 - share)[:, None] + own * share[:, None]
    w[co[:, 2] > joint + 0.04 * k] = np.eye(9)[0]
    made = [(co, w, faces, uvs)]
    cuff = WRIST[who.child] * k - 0.022
    for side in (1, -1):
        mine = body & (arms > 0.45) & (who.co[:, 0] * side > 0)
        levels = np.r_[np.linspace(cuff, joint - 0.06 * k, 13), np.linspace(joint - 0.03 * k, joint + 0.04 * k, 4)]
        turn = around(ARM_SIDES)
        mid, far = rings(who.co[mine], levels, turn, 0.025)
        far = soften(far) + thick * 0.8
        mid = soften(mid)
        for i in range(len(far) - 6, len(far)):
            far[i], mid[i] = np.minimum(far[i], far[i - 1]), mid[len(far) - 7]
        far[-4:] *= np.array([0.97, 0.88, 0.68, 0.34])[:, None]  # the top is round
        levels[-1] += 0.006
        levels = np.r_[cuff + 0.015, levels]
        mid, far = np.r_[mid[:1], mid], np.r_[far[:1] * 0.6, far]
        v = SLEEVE[0] + (SLEEVE[1] - SLEEVE[0]) * np.clip((levels - cuff) / (joint + 0.04 * k - cuff), 0, 1)
        co, faces, uvs = loft(mid, far, levels, turn, (0.5, 1) if wool else (0, 0.5), v, True)
        co[:, 2] = settle(co)
        made.append((co, borrow(who, body & (arms > 0.15) & (who.co[:, 0] * side > 0), co), faces, uvs))
    # what nobody sees any more
    z = who.co[:, 2]
    hidden = body & np.where(arms > 0.5, z > cuff + 0.03, z > hem + 0.025)
    who.drop(lambda f, s: (s.endswith('_Body') and hidden[f].all()) or (s.endswith('_Head') and (z[f] < joint + 0.035 * k).all()))
    for one in made:
        who.add(*one, SLOT)


def ring_of(who, z, angles):
    """The outline of everything worn so far at a height, arms left out."""
    used = np.zeros(len(who.co), bool)
    for f, s in zip(who.faces, who.slot):
        if 'Opacity' not in who.slots[s]:
            used[f] = True
    p = who.co[used & (who.arms() < 0.5) & (np.abs(who.co[:, 2] - z) < 0.02)][:, :2]
    return p


def scarf(who):
    k, joint = who.size, who.fit['shoulder'] * who.size
    n, angles = 20, around(20)
    base = joint + 0.07 * k
    middle, oval, nape = neck_of(who, joint + 0.11 * k, angles)
    far = oval + 0.016 * k
    front = -np.sin(angles)  # 1 in front
    rows = []
    # two turns of wool, one on the other: a section with two bumps
    for z, out in ((-0.012, -0.02), (-0.022, 0.012), (-0.008, 0.027), (0.012, 0.024), (0.020, 0.013), (0.030, 0.022), (0.046, 0.018), (0.056, 0.002), (0.050, -0.02)):
        rows.append((base + (z + nape / k * (0.5 - 0.5 * front) - 0.008 * front + 0.004 * np.sin(3 * angles + z * 90)) * k, far + (out + 0.004 * front + 0.003 * np.sin(5 * angles + z * 60)) * k))
    co, faces, uvs = loft([middle] * len(rows), [r[1] for r in rows], [r[0] for r in rows], angles, (0, 1), np.linspace(*KNIT, len(rows)))
    who.add(co, np.tile(np.eye(9)[0], (len(co), 1)), faces, uvs, SLOT)
    # one end hangs on the chest, a little on the left
    rows, long = 8, 0.27 * k
    co, uvs, faces = [], [], []
    for i in range(rows):
        z = base - 0.03 * k - long * i / (rows - 1)
        for layer in (0.014, 0.004):
            for x in (0.012, 0.045, 0.078):
                x = x * k + 0.004 * np.sin(i * 1.3)
                strip = ring_of(who, z, angles)
                strip = strip[(np.abs(strip[:, 0] - x) < 0.03) & (strip[:, 1] < 0.05)]
                y = strip[:, 1].min() if len(strip) else co[-6][1]
                co.append([x, y - layer, z])
    co = np.array(co)
    y = co[:, 1].reshape(rows, 2, 3)
    y[:, :, :] = y.min(axis=2, keepdims=True) * 0.7 + y * 0.3
    y[0] += 0.016 * k
    for i in range(1, rows):  # cloth does not follow every hollow
        y[i] = np.minimum(y[i], y[i - 1] + 0.016)
    co[:, 1] = y.ravel()
    loop = (0, 1, 2, 5, 4, 3)
    at = np.linspace(KNIT[1], KNIT[0], rows)
    for i in range(rows - 1):
        for a in range(6):
            p0, p1 = loop[a], loop[(a + 1) % 6]
            faces.append([i * 6 + p0, (i + 1) * 6 + p0, (i + 1) * 6 + p1, i * 6 + p1])
            u0, u1 = a * 0.04, (a + 1) * 0.04
            uvs.append([(u0, at[i]), (u0, at[i + 1]), (u1, at[i + 1]), (u1, at[i])])
    for a in ((5, 4, 3), (5, 3, 2), (5, 2, 0), (0, 2, 1)):
        faces.append([(rows - 1) * 6 + loop[i] for i in a])
        uvs.append([(i * 0.04, KNIT[0]) for i in a])
    who.add(co, np.tile(np.eye(9)[0], (len(co), 1)), faces, uvs, SLOT)


def hat(who):
    k, angles = who.size, around(20)
    head = who.of('Head')
    tall = who.co[head, 2].max()
    deep = (0.118 if who.child else 0.112) * (0.35 + 0.65 * k)  # how far the brim is under the top
    front = -np.sin(angles)
    line = tall - deep + 0.022 * front  # higher on the forehead
    top = who.co[head & (who.co[:, 2] > tall - deep - 0.03)]
    middle = (top[:, :2].max(axis=0) + top[:, :2].min(axis=0)) / 2
    steps = np.array([0, 0.0, 0.2, 0.36, 0.42, 0.6, 0.75, 0.87, 0.95, 1.0])
    _mid, far = rings(top, np.minimum(tall - deep + deep * steps, tall - 0.004), angles, 0.018, middle)
    far = np.maximum(soften(far, 1), 0.02)
    extra = np.array([-0.006, 0.013, 0.015, 0.014, 0.008, 0.009, 0.010, 0.010, 0.006, -0.004])
    levels = [line + (tall + 0.024 - line) * s for s in steps]
    levels[0] = levels[0] + 0.008
    far = far + extra[:, None]
    far = far[4] * np.array([0, 0, 0, 0, 1, 0.99, 0.93, 0.79, 0.58, 0.28])[:, None] + far * (np.arange(10) < 4)[:, None]
    co, faces, uvs = loft([middle] * len(steps), far, levels, angles, (0, 1), KNIT[0] + (KNIT[1] - KNIT[0]) * steps, True)
    # the hair under it goes
    z, rim = who.co[:, 2], tall - deep + 0.022 * -(who.co[:, 1] - middle[1]) / 0.09
    under = z > rim + 0.004
    scalp = z > rim + 0.03
    who.drop(lambda f, s: (s.endswith('_Opacity') and under[f].any()) or (s.endswith('_Head') and scalp[f].all()))
    if who.child:
        # a pompon
        r, t = 0.032, np.linspace(-np.pi / 2, np.pi / 2, 7)
        turn = around(8)
        ball = loft([middle] * 7, [np.full(8, max(r * np.cos(a), 0.002)) for a in t], [tall + 0.042 + r * np.sin(a) for a in t], turn, (0, 0.5), np.linspace(*KNIT, 7), True)
        who.add(ball[0], np.tile(np.eye(9)[0], (len(ball[0]), 1)), ball[1], ball[2], SLOT)
    who.add(co, np.tile(np.eye(9)[0], (len(co), 1)), faces, uvs, SLOT)


def texture(out, n=1024):
    """Pale cloth, dyed in the game; heights first, then colour and normals from them."""
    rng = np.random.default_rng(11)
    v, u = np.mgrid[0:n, 0:n] / n
    high, colour = np.zeros((n, n)), np.full((n, n), 0.82)

    def within(part, a=0, b=1):
        return (v >= part[0] - 0.01) & (v < part[1] + 0.01) & (u >= a) & (u < b)
    creases = spread((n, n), rng, 120)
    # knitted: ribs
    part = within(KNIT)
    rib = np.abs(np.sin(u * 64 * np.pi))
    high[part] = (2.2 * rib + 0.5 * np.abs(np.sin(v * n * 0.45)))[part]
    colour[part] = (0.58 + 0.28 * rib)[part]
    # padded: horizontal tubes, pinched at the seams
    for where, times in ((within(JACKET), 9), (within(SLEEVE, 0, 0.5), 8)):
        a = JACKET if times == 9 else SLEEVE
        t = (v - a[0]) / (a[1] - a[0]) * times
        bulge = np.sqrt(np.abs(np.sin(t * np.pi)))
        pinch = (1 - bulge) * np.sin(u * 2 * np.pi * 60 + 9 * creases)
        high[where] = (13 * bulge + 1.3 * pinch + 9 * creases)[where]
        colour[where] = (0.50 + 0.34 * bulge + 0.05 * pinch)[where]
    # wool: short hair, soft folds
    grain = rng.normal(size=(n, n))
    for where in (within(COAT), within(SLEEVE, 0.5, 1)):
        high[where] = (0.35 * grain + 5 * creases)[where]
        colour[where] = (0.76 + 0.03 * grain + 0.02 * creases)[where]
    # fronts: a zip, a row of buttons, pockets, collar
    zip_ = within(JACKET) & (np.abs(u - 0.5) < 0.006)
    colour[zip_] = np.where((v * n).astype(int) % 4 < 2, 0.2, 0.45)[zip_]
    high[zip_] = 3
    flap = np.abs(u - 0.53)
    edge = within(COAT) & (flap < 0.0025)
    colour[edge], high[edge] = 0.35, high[edge] - 3
    for b in range(5):
        knob = ((u - 0.505) * 1.0) ** 2 + ((v - (0.49 + 0.036 * b)) * 1.0) ** 2 < 0.0055 ** 2
        colour[knob], high[knob] = 0.22, 4
    for part_, level, long in ((JACKET, 0.785, 0.035), (COAT, 0.565, 0.012)):
        for x in (0.36, 0.64):
            slot = (np.abs(u - x - (v - level) * (0.5 if x < 0.5 else -0.5)) < (0.004 if long > 0.02 else 0.032)) & (np.abs(v - level) < long)
            colour[slot], high[slot] = 0.58, high[slot] - 2
    gx = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) / 2
    gy = (np.roll(high, -1, 0) - np.roll(high, 1, 0)) / 2  # rows from below
    nx, ny = -0.5 * gx, 0.5 * gy  # green downwards, as Unreal wants it
    k = 1 / np.sqrt(nx ** 2 + ny ** 2 + 1)
    one = np.ones((n, n))
    store(np.dstack((colour, colour, colour, one)), out / 'T_Real_Winter_CoatColor.png')
    store(np.dstack((0.5 + 0.5 * nx * k, 0.5 + 0.5 * ny * k, 0.5 + 0.5 * k, one)), out / 'T_Real_Winter_CoatNormal.png')


def main(folder, only):
    base = json.loads((folder / 'people.json').read_text())
    path = folder / 'outfits.json'
    table = json.loads(path.read_text()) if path.exists() else {}
    texture(folder)
    for name in only or OUTFITS:
        jobs = (['L'] if name in LONG else []) + (['S'] if name in SHORT else []) + ['W']
        for letter in jobs:
            who = Person(folder, name)
            if letter != 'W':
                sleeves(who, folder, name, letter)
            else:
                if name == 'BoyB':
                    sleeves(who, folder, name, 'L')  # the trousers show
                wear = OUTFITS[name].split()
                if wear[0] in ('coat', 'jacket'):
                    coat(who, wear[0])
                if 'scarf' in wear:
                    scarf(who)
                if 'hat' in wear:
                    hat(who)
            row = who.save(name + letter, folder)
            table[name + letter] = {'back': row['back'], 'front': row['front']}
            print('REAL {{TEXT("SK_Real_{}"), {}f, {}f, {}f, {}f, {}f}}, // {} triangles'.format(name + letter, base[name]['height'], base[name]['side'], base[name]['fore'], row['back'], row['front'], row['triangles']))
    path.write_text(json.dumps(dict(sorted(table.items())), indent=1))


if __name__ == '__main__':
    rest = sys.argv[sys.argv.index('--') + 1:]
    main(Path(rest[0]), rest[1:])
