"""The partial import of unreal/scripts/build_level.py: reading the .glb, hashing its meshes, writing a .glb with only some of them.

build_level.py runs main() when it is loaded, so only the three pure functions are taken from its source. No Unreal needed.
"""
import ast
import hashlib
import importlib.util
import json
import os
import struct
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PURE = ('read_glb', 'mesh_hashes', 'write_part')


def load_pure():
    path = ROOT / 'unreal' / 'scripts' / 'build_level.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in PURE]
    scope = {'hashlib': hashlib, 'json': json, 'os': os, 'struct': struct}
    exec(compile(tree, str(path), 'exec'), scope)
    return [scope[name] for name in PURE]


def load_city_diff():
    spec = importlib.util.spec_from_file_location('city_diff', ROOT / 'tools' / 'city_diff.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


read_glb, mesh_hashes, write_part = load_pure()
city_diff = load_city_diff()

MATERIALS = ('M_Asphalt', 'M_Brick', 'M_Grass')
# name, material, x of the first vertex, number of triangles (an odd number of 16-bit indices needs padding)
MESHES = (('Roads_0_0', 'M_Asphalt', 1.0, 1), ('Block_0_0', 'M_Brick', 2.0, 2), ('Areas_0_0', 'M_Grass', 3.0, 3))


def make_glb(meshes=MESHES, materials=MATERIALS, translations=None):
    """The bytes of a small .glb, laid out as tools/export_gltf.mjs does: one buffer view per accessor."""
    gltf = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'name': 'City', 'nodes': []}], 'nodes': [], 'meshes': [],
            'materials': [{'name': m} for m in materials], 'bufferViews': [], 'accessors': []}
    binary = b''

    def add(chunk, **accessor):
        nonlocal binary
        gltf['bufferViews'].append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(chunk)})
        gltf['accessors'].append(dict(accessor, bufferView=len(gltf['bufferViews']) - 1))
        binary += chunk + b'\0' * (-len(chunk) % 4)
        return len(gltf['accessors']) - 1

    for name, material, x, triangles in meshes:
        points = [(x, 0.0, 0.0)] + [(float(i), 1.0, float(i * i)) for i in range(1, triangles + 2)]
        position = add(struct.pack(f'<{3 * len(points)}f', *sum(points, ())), componentType=5126, count=len(points), type='VEC3',
                       min=[min(p[i] for p in points) for i in range(3)], max=[max(p[i] for p in points) for i in range(3)])
        normal = add(struct.pack('<3f', 0, 1, 0) * len(points), componentType=5126, count=len(points), type='VEC3')
        corners = [c for i in range(triangles) for c in (0, i + 1, i + 2)]
        indices = add(struct.pack(f'<{len(corners)}H', *corners), componentType=5123, count=len(corners), type='SCALAR')
        gltf['meshes'].append({'name': name, 'primitives': [
            {'attributes': {'POSITION': position, 'NORMAL': normal}, 'indices': indices, 'material': materials.index(material)}]})
        node = {'name': name, 'mesh': len(gltf['meshes']) - 1}
        if translations and name in translations:
            node['translation'] = translations[name]
        gltf['scenes'][0]['nodes'].append(len(gltf['nodes']))
        gltf['nodes'].append(node)
    gltf['buffers'] = [{'byteLength': len(binary)}]
    text = json.dumps(gltf).encode()
    text += b' ' * (-len(text) % 4)
    return (struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(binary)) + struct.pack('<II', len(text), 0x4E4F534A) + text
            + struct.pack('<II', len(binary), 0x004E4942) + binary)


def contents(gltf, binary, name):
    """What a mesh is, whatever its place in the file: [(material, {attribute: (accessor without its view, bytes)})]."""
    mesh = next(m for m in gltf['meshes'] if m['name'] == name)
    out = []
    for part in mesh['primitives']:
        data = {}
        for key, i in [*part['attributes'].items(), ('indices', part['indices'])]:
            accessor = dict(gltf['accessors'][i])
            view = gltf['bufferViews'][accessor.pop('bufferView')]
            data[key] = (accessor, binary[view['byteOffset']:view['byteOffset'] + view['byteLength']])
        out.append((gltf['materials'][part['material']]['name'], data))
    return out


class PartialImportTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def read(self, data):
        path = self.folder / 'city.glb'
        path.write_bytes(data)
        return read_glb(str(path))

    def part(self, city, names, folder='part'):
        path = self.folder / folder / 'city.glb'  # write_part must make the folder
        write_part(*city, names, str(path))
        return path

    def hashes(self, *args, **kwargs):
        return mesh_hashes(*self.read(make_glb(*args, **kwargs)))

    def test_part_has_only_the_mesh_with_the_same_data(self):
        city = self.read(make_glb())
        for name, material, _x, _n in MESHES:
            with self.subTest(name):
                gltf, binary = read_glb(str(self.part(city, {name})))
                self.assertEqual([m['name'] for m in gltf['meshes']], [name])
                self.assertEqual([m['name'] for m in gltf['materials']], [material])
                self.assertEqual(contents(gltf, binary, name), contents(*city, name))
                self.assertEqual(mesh_hashes(gltf, binary)[name], mesh_hashes(*city)[name])
                self.assertEqual(gltf['nodes'], [{'name': name, 'mesh': 0}])
                self.assertEqual(gltf['scenes'][0]['nodes'], [0])

    def test_part_with_two_meshes(self):
        city = self.read(make_glb())
        names = ['Roads_0_0', 'Areas_0_0']
        gltf, binary = read_glb(str(self.part(city, set(names))))
        self.assertEqual([m['name'] for m in gltf['meshes']], names)
        for name in names:
            self.assertEqual(contents(gltf, binary, name), contents(*city, name))

    def test_part_is_a_valid_container(self):
        data = self.part(self.read(make_glb()), {'Roads_0_0', 'Block_0_0'}).read_bytes()
        magic, version, total, size, kind = struct.unpack('<4sIIII', data[:20])
        self.assertEqual((magic, version, total, kind), (b'glTF', 2, len(data), 0x4E4F534A))
        length, kind = struct.unpack('<II', data[20 + size:28 + size])
        gltf = json.loads(data[20:20 + size])
        self.assertEqual((length, kind), (len(data) - 28 - size, 0x004E4942))
        self.assertEqual(gltf['buffers'], [{'byteLength': length}])
        self.assertEqual([v['byteOffset'] % 4 for v in gltf['bufferViews']], [0] * 6)

    def test_part_keeps_the_node_translation(self):
        city = self.read(make_glb(translations={'Block_0_0': [10.0, 0.0, -5.0]}))
        gltf, _binary = read_glb(str(self.part(city, {'Block_0_0'})))
        self.assertEqual(gltf['nodes'][0].get('translation'), [10.0, 0.0, -5.0])

    def test_same_input_same_bytes(self):
        city = self.read(make_glb())
        before = json.dumps(city[0])
        a = self.part(city, {'Roads_0_0', 'Areas_0_0'}, 'a').read_bytes()
        b = self.part(city, {'Areas_0_0', 'Roads_0_0'}, 'b').read_bytes()
        self.assertEqual(a, b)
        self.assertEqual(json.dumps(city[0]), before)  # the city itself is left as it was

    def test_hash_ignores_the_other_meshes(self):
        old = self.hashes()
        new = self.hashes((('Trees_0_0', 'M_Leaves', 9.0, 5),) + MESHES, ('M_Leaves',) + MATERIALS)
        self.assertEqual({k: new[k] for k in old}, old)
        self.assertEqual(len(set(new.values())), 4)

    def test_hash_sees_a_vertex_and_a_material(self):
        old = self.hashes()
        for change in (('Block_0_0', 'M_Brick', 2.5, 2), ('Block_0_0', 'M_Grass', 2.0, 2)):
            with self.subTest(change):
                new = self.hashes((MESHES[0], change, MESHES[2]))
                self.assertEqual([k for k in old if new[k] != old[k]], ['Block_0_0'])


class CityDiffTest(unittest.TestCase):
    def test_same_hashes_as_build_level(self):
        data = make_glb()
        size = struct.unpack('<I', data[12:16])[0]
        self.assertEqual(city_diff.mesh_hashes(data), mesh_hashes(json.loads(data[20:20 + size]), data[28 + size:]))

    def test_rows_ignore_order_and_numbering(self):
        a = {'note': 'x', 'shops': [{'name': 'Bar', 'index': 0, 'x': 1}, {'name': 'Forno', 'index': 1, 'x': 2}]}
        b = {'note': 'y', 'shops': [{'x': 2, 'name': 'Forno', 'index': 0}, {'x': 1, 'name': 'Bar', 'index': 1}]}
        self.assertEqual(city_diff.rows('f', json.dumps(a)), city_diff.rows('f', json.dumps(b)))
        b['shops'][0]['x'] = 3
        self.assertEqual(len(city_diff.rows('f', json.dumps(a))['shops'] - city_diff.rows('f', json.dumps(b))['shops']), 1)

    def test_rows_of_instances(self):
        data = json.dumps({'instances': {'tree|green': [[1, 2], [3, 4]]}, 'other': [1]})
        self.assertEqual(city_diff.rows('f', data), {'tree|green': {'[1, 2]', '[3, 4]'}})


if __name__ == '__main__':
    unittest.main()
