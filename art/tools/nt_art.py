"""Shared Blender helpers of the art track: every model of art/ASSETS.md is a short Python script built on this file.

Works inside Blender (`blender --background --python art/tools/build_props.py`) and with the `bpy` module from PyPI
(`python art/tools/build_props.py`), so models can be rebuilt on any PC and in the cloud.

Modelling rules: metres, Z up, the FRONT of an asset faces Blender's -Y, so what is on the left of someone looking
at the front is at -X. UVs are in metres (1 UV = 1 m); how many metres a texture covers is in art/materials.json.

Export rule (`Asset.finish`): the mesh is written to the FBX already turned and scaled the way Unreal wants it, in
centimetres, with the front at +X, no object transform and the FBX axes that Unreal's importer uses natively. So the
result does not depend on importer options (scene units, "force front X axis") that differ between Unreal versions:
    Blender (x, y, z) m  ->  Unreal (-y, -x, z) x 100 cm
"""
import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'art'
MATERIALS = json.loads((ART / 'materials.json').read_text(encoding='utf-8'))['sets']
SHARP = math.radians(38)

FBX_SETTINGS = dict(
    use_selection=True, object_types={'MESH', 'EMPTY'}, global_scale=0.01, apply_scale_options='FBX_SCALE_NONE',
    axis_forward='Y', axis_up='Z', apply_unit_scale=True, use_space_transform=True, use_mesh_modifiers=True,
    mesh_smooth_type='FACE', use_tspace=True, add_leaf_bones=False, bake_anim=False, path_mode='STRIP')


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    s.unit_settings.system, s.unit_settings.scale_length, s.unit_settings.length_unit = 'METRIC', 1.0, 'METERS'


def _image(set_name, map_name):
    for ext in ('png', 'jpg'):
        p = ART / 'textures' / set_name / 'T_{}_{}.{}'.format(set_name, map_name, ext)
        if p.exists():
            img = bpy.data.images.load(str(p), check_existing=True)
            img.colorspace_settings.name = 'sRGB' if map_name == 'BaseColor' else 'Non-Color'
            return img
    return None


def material(name):
    """M_<Set>: the texture set of art/textures/<Set>/, tiled every `tile_metres` metres (art/materials.json)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    set_name = name[2:]
    info = MATERIALS[set_name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    bsdf = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    uv = t.nodes.new('ShaderNodeTexCoord')
    mapping = t.nodes.new('ShaderNodeMapping')
    k = 1.0 / info.get('tile_metres', 1)
    mapping.inputs['Scale'].default_value = (k, k, k)
    t.links.new(uv.outputs['UV'], mapping.inputs['Vector'])

    def tex(map_name):
        img = _image(set_name, map_name)
        if img is None:
            return None
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = img
        t.links.new(mapping.outputs['Vector'], n.inputs['Vector'])
        return n
    base = tex('BaseColor')
    t.links.new(base.outputs['Color'], bsdf.inputs['Base Color'])
    if info.get('masked'):
        t.links.new(base.outputs['Alpha'], bsdf.inputs['Alpha'])
    normal, orm = tex('Normal'), tex('ORM')
    if normal:
        nm = t.nodes.new('ShaderNodeNormalMap')
        t.links.new(normal.outputs['Color'], nm.inputs['Color'])
        t.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    if orm:
        sep = t.nodes.new('ShaderNodeSeparateColor')
        t.links.new(orm.outputs['Color'], sep.inputs['Color'])
        t.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
        t.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    return m


def _basis(axis):
    return {'z': Matrix.Identity(4), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y'),
            'y': Matrix.Rotation(-math.pi / 2, 4, 'X')}[axis]


class Asset:
    """One SM_ mesh made of primitives, plus its UCX_ collision boxes."""

    def __init__(self, name, category, budget, collision=True):
        self.name, self.category, self.budget = name, category, budget
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.slots, self.ucx, self.need_collision = [], [], collision

    # ---- adding geometry ----
    def slot(self, mat):
        if mat not in self.slots:
            self.slots.append(mat)
        return self.slots.index(mat)

    def _add(self, src, mat, matrix=None, smooth=True, uv='box', strip=None, offset=(0, 0)):
        """Merges the temporary bmesh `src`. uv: 'box' projects in metres on the face's dominant plane, 'keep' uses
        the UVs already on src. strip: (v0, v1) in metres, squeezes the short side of each face into a trim strip."""
        if matrix is not None:
            bmesh.ops.transform(src, matrix=matrix, verts=src.verts)
            if matrix.determinant() < 0:
                bmesh.ops.reverse_faces(src, faces=src.faces)
        src.normal_update()
        index = self.slot(mat)
        old = src.loops.layers.uv.active
        remap = {v: self.bm.verts.new(v.co) for v in src.verts}
        for f in src.faces:
            try:
                g = self.bm.faces.new([remap[v] for v in f.verts])
            except ValueError:
                continue
            g.material_index, g.smooth = index, smooth
            if uv == 'keep' and old:
                for a, b in zip(g.loops, f.loops):
                    a[self.uv].uv = b[old].uv
                continue
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            pick = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
            pts = [(v.co[pick[0]], v.co[pick[1]]) for v in f.verts]
            if strip:
                u0, w0 = min(p[0] for p in pts), min(p[1] for p in pts)
                du, dw = max(p[0] for p in pts) - u0, max(p[1] for p in pts) - w0
                room = (strip[1] - strip[0]) - 0.012
                if dw > du:
                    pts = [(p[1], p[0]) for p in pts]
                    u0, w0, du, dw = w0, u0, dw, du
                k = min(1.0, room / dw) if dw > 1e-6 else 1.0
                pts = [(p[0], strip[0] + 0.006 + (p[1] - w0) * k) for p in pts]
            for loop, p in zip(g.loops, pts):
                loop[self.uv].uv = (p[0] + offset[0], p[1] + offset[1])
        src.free()
        return self

    def box(self, size, at, mat, bevel=0.0, rot=None, seg=1, **kw):
        """Box of `size` centred in `at`; rot: Euler degrees (x, y, z)."""
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1.0)
        bmesh.ops.scale(b, vec=size, verts=b.verts)
        if bevel:
            bmesh.ops.bevel(b, geom=list(b.edges), offset=min(bevel, min(size) * 0.45), segments=seg, affect='EDGES',
                            profile=0.5)
        m = Matrix.Translation(at)
        if rot:
            for a, axis in zip(rot, 'XYZ'):
                m = m @ Matrix.Rotation(math.radians(a), 4, axis)
        return self._add(b, mat, m, smooth=bool(bevel and seg > 1), **kw)

    def cyl(self, r, length, at, mat, axis='z', seg=16, r2=None, cap=True, rot=None, **kw):
        """Cylinder or cone centred in `at` along `axis`."""
        b = bmesh.new()
        layer = b.loops.layers.uv.new('u')
        r2 = r if r2 is None else r2
        rings = []
        for z, rr in ((-length / 2, r), (length / 2, r2)):
            rings.append([b.verts.new((rr * math.cos(2 * math.pi * i / seg), rr * math.sin(2 * math.pi * i / seg), z))
                          for i in range(seg)])
        girth = 2 * math.pi * max(r, r2)
        for i in range(seg):
            j = (i + 1) % seg
            f = b.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
            for loop, (u, v) in zip(f.loops, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))):
                loop[layer].uv = (u / seg * girth, v * length)
        if cap:
            for ring, flip in ((rings[0], True), (rings[1], False)):
                f = b.faces.new(ring[::-1] if flip else ring)
                for loop in f.loops:
                    loop[layer].uv = (loop.vert.co.x, loop.vert.co.y)
        m = Matrix.Translation(at)
        if rot:
            for a, ax in zip(rot, 'XYZ'):
                m = m @ Matrix.Rotation(math.radians(a), 4, ax)
        kw.setdefault('uv', 'keep')
        return self._add(b, mat, m @ _basis(axis), **kw)

    def lathe(self, profile, at, mat, seg=20, **kw):
        """Surface of revolution around Z; profile: (radius, z) from bottom to top."""
        b = bmesh.new()
        layer = b.loops.layers.uv.new('u')
        rings = [[b.verts.new((max(r, 1e-4) * math.cos(2 * math.pi * i / seg), max(r, 1e-4) * math.sin(2 * math.pi * i / seg), z))
                  for i in range(seg)] for r, z in profile]
        girth = 2 * math.pi * max(r for r, _ in profile)
        run = 0.0
        for k in range(len(profile) - 1):
            step = math.dist(profile[k], profile[k + 1])
            for i in range(seg):
                j = (i + 1) % seg
                f = b.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
                for loop, (u, v) in zip(f.loops, ((i, run), (i + 1, run), (i + 1, run + step), (i, run + step))):
                    loop[layer].uv = (u / seg * girth, v)
            run += step
        kw.setdefault('uv', 'keep')
        return self._add(b, mat, Matrix.Translation(at), **kw)

    def tube(self, points, r, mat, seg=8, closed=False, **kw):
        """Round bar along a polyline (mitred joints)."""
        pts = [Vector(p) for p in points]
        b = bmesh.new()
        layer = b.loops.layers.uv.new('u')
        n = len(pts)
        radii = r if isinstance(r, (list, tuple)) else [r] * n
        rings, up = [], None
        for i, p in enumerate(pts):
            before = (p - pts[i - 1]).normalized() if i or closed else (pts[1] - p).normalized()
            after = (pts[(i + 1) % n] - p).normalized() if i < n - 1 or closed else before
            d = (before + after).normalized() if (before + after).length > 1e-6 else before
            if up is None:
                up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
            side = d.cross(up).normalized()
            up = side.cross(d).normalized()
            rings.append([b.verts.new(p + (side * math.cos(2 * math.pi * k / seg) + up * math.sin(2 * math.pi * k / seg)) * radii[i])
                          for k in range(seg)])
        run = 0.0
        for i in range(n if closed else n - 1):
            a, c = rings[i], rings[(i + 1) % n]
            step = (pts[(i + 1) % n] - pts[i]).length
            for k in range(seg):
                j = (k + 1) % seg
                f = b.faces.new((a[k], a[j], c[j], c[k]))
                g = 2 * math.pi * max(radii)
                for loop, (u, v) in zip(f.loops, ((k, run), (k + 1, run), (k + 1, run + step), (k, run + step))):
                    loop[layer].uv = (u / seg * g, v)
            run += step
        if not closed:
            b.faces.new(rings[0][::-1])
            b.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        kw.setdefault('uv', 'keep')
        return self._add(b, mat, None, **kw)

    def prism(self, outline, depth, mat, axis='y', at=(0, 0, 0), bevel=0.0, seg=1, smooth=False, **kw):
        """A 2D outline extruded by `depth`, centred on the axis. axis 'y': outline in (x, z); 'x': (y, z); 'z': (x, y)."""
        put = {'y': lambda a, c, d: (a, d, c), 'x': lambda a, c, d: (d, a, c), 'z': lambda a, c, d: (a, c, d)}[axis]
        b = bmesh.new()
        lo = [b.verts.new(put(a, c, -depth / 2)) for a, c in outline]
        hi = [b.verts.new(put(a, c, depth / 2)) for a, c in outline]
        b.faces.new(lo)
        b.faces.new(hi[::-1])
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            b.faces.new((lo[j], lo[i], hi[i], hi[j]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if bevel:
            bmesh.ops.bevel(b, geom=list(b.edges), offset=bevel, segments=seg, affect='EDGES', profile=0.5)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        return self._add(b, mat, Matrix.Translation(at), smooth=smooth, **kw)

    def quad(self, points, mat, uvs=None, smooth=False, both=False, **kw):
        b = bmesh.new()
        layer = b.loops.layers.uv.new('u')
        vs = [b.verts.new(p) for p in points]
        f = b.faces.new(vs)
        if uvs:
            for loop, u in zip(f.loops, uvs):
                loop[layer].uv = u
        if both:
            g = b.faces.new([b.verts.new(p) for p in reversed(points)])
            if uvs:
                for loop, u in zip(g.loops, reversed(uvs)):
                    loop[layer].uv = u
        return self._add(b, mat, None, smooth=smooth, uv='keep' if uvs else 'box', **kw)

    def grid(self, rows, mat, smooth=True, close_u=False, uvs=None, flip=False, **kw):
        """A surface through rows of points (all rows the same length)."""
        b = bmesh.new()
        layer = b.loops.layers.uv.new('u')
        vs = [[b.verts.new(p) for p in row] for row in rows]
        m = len(rows[0])
        for i in range(len(rows) - 1):
            for k in range(m if close_u else m - 1):
                q = (k + 1) % m
                try:
                    f = b.faces.new((vs[i][k], vs[i][q], vs[i + 1][q], vs[i + 1][k]))
                except ValueError:
                    continue
                if uvs:
                    for loop, u in zip(f.loops, (uvs[i][k], uvs[i][k + 1], uvs[i + 1][k + 1], uvs[i + 1][k])):
                        loop[layer].uv = u
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5)
        if flip:
            bmesh.ops.reverse_faces(b, faces=b.faces)
        return self._add(b, mat, None, smooth=smooth, uv='keep' if uvs else 'box', **kw)

    def collide(self, size, at):
        """A UCX_ box: what cars and people hit."""
        self.ucx.append((size, at))
        return self

    def collide_hull(self, points):
        """A UCX_ convex shape around `points`: ramps and stairs (a smooth slope under the steps)."""
        self.ucx.append(list(points))
        return self

    # ---- finishing ----
    crown = None  # (centre, radii) of the foliage: its cards are shaded as one soft volume

    def _crown_normals(self, me, turn):
        leafy = {i for i, n in enumerate(self.slots) if MATERIALS[n[2:]].get('masked')}
        if not leafy or not self.crown:
            return
        centre, radii = Vector(self.crown[0]), self.crown[1]
        back, spin = turn.inverted(), turn.to_3x3().normalized()
        normals = [Vector(n.vector) for n in me.corner_normals]
        for p in me.polygons:
            if p.material_index in leafy:
                for k in p.loop_indices:
                    d = back @ me.vertices[me.loops[k].vertex_index].co - centre
                    n = Vector((d.x / radii[0] ** 2, d.y / radii[1] ** 2, d.z / radii[2] ** 2 + 0.12))
                    normals[k] = (spin @ n).normalized()
        me.normals_split_custom_set(normals)

    def _objects(self, bake):
        """The mesh objects; bake=True turns them into the Unreal frame in centimetres (see the module docstring)."""
        turn = Matrix(((0, -100, 0, 0), (100, 0, 0, 0), (0, 0, 100, 0), (0, 0, 0, 1))) if bake else Matrix.Identity(4)
        me = bpy.data.meshes.new(self.name)
        bm = self.bm.copy()
        bmesh.ops.transform(bm, matrix=turn, verts=bm.verts)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me)
        bm.free()
        for s in self.slots:
            me.materials.append(material(s))
        me.set_sharp_from_angle(angle=SHARP)
        self._crown_normals(me, turn)
        ob = bpy.data.objects.new(self.name, me)
        out = [ob]
        for i, part in enumerate(self.ucx, 1):
            b = bmesh.new()
            if isinstance(part, list):
                hull = bmesh.ops.convex_hull(b, input=[b.verts.new(turn @ Vector(p)) for p in part])
                assert not hull['geom_interior'], self.name + ': points inside a UCX_ hull'
                bmesh.ops.recalc_face_normals(b, faces=b.faces)
            else:
                size, at = part
                bmesh.ops.create_cube(b, size=1.0)
                bmesh.ops.transform(b, matrix=turn @ Matrix.Translation(at) @ Matrix.Diagonal((*size, 1)), verts=b.verts)
            name = 'UCX_{}_{:02d}'.format(self.name, i)
            cm = bpy.data.meshes.new(name)
            b.to_mesh(cm)
            b.free()
            c = bpy.data.objects.new(name, cm)
            c.display_type = 'WIRE'
            c.hide_render = True
            out.append(c)
        return out

    def export(self):
        """Writes art/exports/<Category>/<Name>.fbx, checks the contract and returns the object for the .blend."""
        tris = sum(len(f.verts) - 2 for f in self.bm.faces)
        xs = [v.co for v in self.bm.verts]
        size = [max(v[i] for v in xs) - min(v[i] for v in xs) for i in range(3)]
        low = min(v.z for v in xs)
        assert tris <= self.budget, '{}: {} triangles, budget {}'.format(self.name, tris, self.budget)
        assert not self.need_collision or self.ucx, self.name + ': no UCX_ collision'
        baked = self._objects(True)
        for o in baked:
            bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT')
        for o in baked:
            o.select_set(True)
        bpy.context.view_layer.objects.active = baked[0]
        path = ART / 'exports' / self.category / (self.name + '.fbx')
        path.parent.mkdir(parents=True, exist_ok=True)
        # the FBX nodes must have the contract's names: Blender objects are renamed after this
        for o in baked:
            o.name = o.name.split('.')[0]
        bpy.ops.export_scene.fbx(filepath=str(path), **FBX_SETTINGS)
        for o in baked:
            me = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
        print('{:34s} {:6d} tris  {:.2f} x {:.2f} x {:.2f} m (front-back = second), bottom {:+.2f}  {}'.format(
            self.name, tris, *size, low, ' '.join(self.slots)))
        self.report = dict(asset=self.name, triangles=tris, size_blender_m=[round(s, 3) for s in size],
                           bottom_m=round(low, 3), materials=self.slots, collision_boxes=len(self.ucx))
        return self

    def place(self, at=(0, 0, 0), collection=None):
        """Adds the model, as authored, to the .blend scene."""
        for o in self._objects(False):
            o.location = at
            (collection or bpy.context.scene.collection).objects.link(o)
        return self


# ---- scene, render, save ----

def studio(target, eye, lens=45, sun=(50, 0, 35), ground=True, strength=0.9):
    s = bpy.context.scene
    w = bpy.data.worlds.new('Sky')
    s.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.62, 0.74, 0.9, 1)
    bg.inputs['Strength'].default_value = strength
    light = bpy.data.lights.new('Sun', 'SUN')
    light.energy, light.angle, light.color = 3.6, 0.02, (1, 0.95, 0.87)
    lo = bpy.data.objects.new('Studio_Sun', light)
    lo.rotation_euler = [math.radians(a) for a in sun]
    s.collection.objects.link(lo)
    if ground:
        me = bpy.data.meshes.new('Studio_Ground')
        me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
        g = bpy.data.objects.new('Studio_Ground', me)
        m = bpy.data.materials.new('Studio_Ground')
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (0.32, 0.32, 0.31, 1)
        b.inputs['Roughness'].default_value = 0.95
        me.materials.append(m)
        g.location.z = -0.004
        s.collection.objects.link(g)
    camera(target, eye, lens)


def camera(target, eye, lens=45):
    s = bpy.context.scene
    cam = s.camera
    if cam is None:
        cam = bpy.data.objects.new('Studio_Camera', bpy.data.cameras.new('Studio_Camera'))
        s.collection.objects.link(cam)
        s.camera = cam
    cam.data.lens, cam.data.clip_end = lens, 2000
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


def render(path, size=(1280, 800), samples=24):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'CPU', samples, True
    s.cycles.max_bounces = 4
    s.view_settings.view_transform = 'AgX'
    s.render.resolution_x, s.render.resolution_y = size
    s.render.image_settings.file_format = 'JPEG'
    s.render.image_settings.quality = 88
    s.render.filepath = str(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


def save(name):
    """art/source/<name>.blend with relative texture paths; the models are named and placed side by side."""
    path = ART / 'source' / (name + '.blend')
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)


def write_qa(name, assets):
    path = ART / 'qa' / (name + '.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([a.report for a in assets], indent=2) + '\n', encoding='utf-8')
