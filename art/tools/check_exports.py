"""Reads every art/exports/<Category>/*.fbx as Unreal's importer does and checks it against the pipeline.

    python art/tools/check_exports.py        (with bpy; or: blender --background --python art/tools/check_exports.py)

Unreal reads the raw centimetres of the file and mirrors Y (right-handed -> left-handed): position = (x, -y, z). The
file must declare centimetres and Unreal's own axes (Z up, -Y front) and have no transform on its objects, so this is
the whole conversion. Prints the size and the extent of every mesh in Unreal's axes; exits with 1 on any problem.
"""
import sys
from pathlib import Path

import bpy  # noqa: F401 (makes Blender's add-ons importable)
from io_scene_fbx import parse_fbx

ART = Path(__file__).resolve().parents[1]


def child(e, name):
    return next((c for c in e.elems if c.id == name), None)


def props(e):
    p = child(e, b'Properties70')
    return {q.props[0].decode(): q.props[4:] for q in p.elems} if p else {}


def check(path):
    root, _version = parse_fbx.parse(str(path))
    problems = []
    g = props(child(root, b'GlobalSettings'))
    want = dict(UnitScaleFactor=1.0, UpAxis=2, UpAxisSign=1, FrontAxis=1, FrontAxisSign=-1, CoordAxis=0, CoordAxisSign=1)
    for k, v in want.items():
        if g[k][0] != v:
            problems.append('{} is {} instead of {}'.format(k, g[k][0], v))
    objects = child(root, b'Objects')
    names, meshes = {}, {}
    for e in objects.elems:
        if e.id == b'Model':
            name = e.props[1].split(b'\x00')[0].decode()
            names[e.props[0]] = name
            for k, neutral in (('Lcl Translation', 0), ('Lcl Rotation', 0), ('Lcl Scaling', 1)):
                v = props(e).get(k)
                if v and any(abs(c - neutral) > 1e-4 for c in v):
                    problems.append('{}: {} is {}'.format(name, k, v))
        if e.id == b'Geometry':
            meshes[e.props[0]] = child(e, b'Vertices').props[0]
    links = {c.props[1]: c.props[2] for c in child(root, b'Connections').elems}
    lines, ucx = [], 0
    for gid, v in meshes.items():
        name = names[links[gid]]
        if name.startswith('UCX_'):
            ucx += 1
            continue
        if name != path.stem:
            problems.append('mesh is called {}'.format(name))
        x, y, z = v[0::3], [-c for c in v[1::3]], v[2::3]
        lines.append('X {:.0f}..{:.0f}  Y {:.0f}..{:.0f}  Z {:.0f}..{:.0f} cm'.format(min(x), max(x), min(y), max(y), min(z), max(z)))
    print('{:36s} {}  {} UCX'.format(path.stem, '; '.join(lines), ucx))
    return ['{}: {}'.format(path.name, p) for p in problems]


found = [p for f in sorted((ART / 'exports').glob('*/*.fbx')) for p in check(f)]
print('\n'.join(found) if found else 'All exports are in centimetres, with Unreal\'s axes and no object transforms.')
if found:
    sys.exit(1)
