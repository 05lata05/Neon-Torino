#!/usr/bin/env python3
"""What changed in the exported city: compares unreal/import/ with the last commit, block by block.

    python tools/city_diff.py            # with HEAD
    python tools/city_diff.py DIR        # with the files in another folder

The committed export is the reference of docs/EXPANSION.md: after a change that should not touch the city this must say "nothing changed".
"""
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = 'unreal/import/'


def mesh_hashes(data):
    """{mesh: hash of its vertices, triangles and materials} of a .glb; the same rule as unreal/scripts/build_level.py."""
    size = struct.unpack('<I', data[12:16])[0]
    gltf, binary, out = json.loads(data[20:20 + size]), data[28 + size:], {}
    for mesh in gltf['meshes']:
        h = hashlib.sha1()
        for part in mesh['primitives']:
            h.update(gltf['materials'][part['material']]['name'].encode())
            for accessor in [*part['attributes'].values(), part['indices']]:
                view = gltf['bufferViews'][gltf['accessors'][accessor]['bufferView']]
                h.update(binary[view['byteOffset']:view['byteOffset'] + view['byteLength']])
        out[mesh['name']] = h.hexdigest()[:16]
    return out


def read(name, folder):
    if folder:
        return (Path(folder) / name).read_bytes()
    return subprocess.run(['git', 'show', 'HEAD:' + FOLDER + name], cwd=ROOT, capture_output=True, check=True).stdout


def rows(name, data):
    """{kind: set of rows} of the big lists of a file, whatever their order."""
    d = json.loads(data)
    lists = d['instances'] if 'instances' in d else {k: v for k, v in d.items() if isinstance(v, list)}
    drop = ('index', 'building', 'number')
    return {k: {json.dumps({a: b for a, b in r.items() if a not in drop} if isinstance(r, dict) else r, sort_keys=True) for r in v} for k, v in lists.items()}


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    now = lambda name: (ROOT / FOLDER / name).read_bytes()  # noqa: E731
    a, b = mesh_hashes(read('santa_rita.glb', folder)), mesh_hashes(now('santa_rita.glb'))
    changed = sorted(k for k in a if k in b and a[k] != b[k])
    quiet = a == b
    looks = [{m['name']: m for m in json.loads(d[20:20 + struct.unpack('<I', d[12:16])[0]])['materials']} for d in (read('santa_rita.glb', folder), now('santa_rita.glb'))]
    paints = sorted(k for k in looks[0] if k in looks[1] and looks[0][k] != looks[1][k])
    if paints:  # no mesh changes for this: build_level.py does not see it
        print('materials changed, change them in Unreal too:', ' '.join(paints))
    if not quiet:
        print(f'meshes: {len(changed)} changed of {len(a)}, {len(set(b) - set(a))} new, {len(set(a) - set(b))} gone:', ' '.join(changed[:40]))
    for name in ('santa_rita_facades.json', 'santa_rita_shops.json', 'santa_rita_scatter.json'):
        x, y = rows(name, read(name, folder)), rows(name, now(name))
        sums = {}
        for k in sorted(set(x) | set(y)):
            s = sums.setdefault(k.split('|')[0], [0, 0, 0])  # all the paints of a model together
            for i, n in enumerate((len(x.get(k, set()) - y.get(k, set())), len(y.get(k, set()) - x.get(k, set())), len(x.get(k, ())))):
                s[i] += n
        for k, (gone, new, all_) in sums.items():
            if gone or new:
                quiet = False
                print(f'{name} {k}: {gone} rows gone, {new} new, of {all_}')
    if quiet and not paints:
        print('nothing changed')


if __name__ == '__main__':
    main()
