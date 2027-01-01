"""Checks of the GTT tram (art/tools/build_tram.py): panes apart from the modules, doorways open and where the code opens them."""
import json
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return f.read()


class Tram(unittest.TestCase):
    def setUp(self):
        self.report = {a['asset']: a for a in json.loads(read('art', 'qa', 'A3.json'))}

    def test_panes_apart(self):
        names = ['SM_GTT8000_Module%d' % i for i in range(5)]
        self.assertEqual(set(self.report), {*names, *[n + '_Glass' for n in names], 'SM_GTT8000_DoorLeaf'})
        apart = re.findall(r"'(\w+)'", re.search(r'^SEE_THROUGH = \((.*?)\)', read('unreal', 'scripts', 'import_art.py'), re.M | re.S)[1])
        for name, asset in self.report.items():
            self.assertTrue(os.path.exists(os.path.join(ROOT, 'art', 'exports', 'Tram', name + '.fbx')), name)
            # see-through slots only on the meshes that import_art.py keeps out of Nanite
            self.assertEqual('M_Shop_Glass' in asset['materials'], name in apart, name)
            if name.endswith('_Glass'):
                self.assertEqual(asset['materials'], ['M_Shop_Glass'])

    def test_budget(self):
        for i, budget in enumerate((60000, 30000, 40000, 30000, 50000)):
            self.assertLessEqual(self.report['SM_GTT8000_Module%d' % i]['triangles'], budget)
            self.assertLessEqual(self.report['SM_GTT8000_Module%d_Glass' % i]['triangles'], 3000)

    def test_doorways_open(self):
        """Measured on the model by the script, with rays through the doorways."""
        for i in (1, 3):
            doors = self.report['SM_GTT8000_Module%d' % i]['doorways']
            self.assertEqual([d['middle_m'] for d in doors], [-1.0, 1.0])
            for d in doors:
                self.assertGreaterEqual(d['clear_width_m'], 1.2)
                self.assertLess(d['floor_m'], 0.4)
                self.assertGreater(d['top_m'], 2.1)

    def test_leaf_as_the_code_wants_it(self):
        header = read('unreal', 'NeonTorino', 'Source', 'NeonTorino', 'Transit', 'GttTram.h')
        size = [float(re.search(name + r' = ([\d.]+)f', header)[1]) / 100 for name in ('LeafWidth', 'LeafHeight')]
        made = self.report['SM_GTT8000_DoorLeaf']['size_blender_m']
        self.assertAlmostEqual(made[0], size[0], delta=0.005)
        self.assertAlmostEqual(made[2], size[1], delta=0.005)


if __name__ == '__main__':
    unittest.main()
