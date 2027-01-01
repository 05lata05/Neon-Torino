"""The cars and trees of the streets: the table of DefaultGame.ini, the C++, the Blender generators and the exports agree.

    python tests/test_cars_trees.py
"""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import street_scene  # noqa: E402


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return f.read()


CPP = ('unreal', 'NeonTorino', 'Source', 'NeonTorino')
FIELDS = ('Mass', 'Torque', 'TopSpeed', 'Drive', 'Grip', 'Brakes', 'Lock', 'Steering', 'Grass')


def models():
    rows = re.findall(r'\{TEXT\("(SM_\w+)"\), ([^}]+)\}', read(*CPP, 'Transit', 'CarModels.cpp'))
    return {name: [float(x.strip().rstrip('f')) for x in numbers.split(',')] for name, numbers in rows}


def specs():
    out = {}
    for line in re.findall(r'^\+Cars=\((.*)\)', read('unreal', 'NeonTorino', 'Config', 'DefaultGame.ini'), re.M):
        row = {k: v.strip('"') for k, v in re.findall(r'(\w+)=("[^"]*"|[^,]+)', line)}
        out[row['Name']] = row
    return out


class Cars(unittest.TestCase):
    def test_every_model_has_its_line(self):
        self.assertEqual(set(models()), set(specs()))
        count = int(re.search(r'int32 Num = (\d+);', read(*CPP, 'Transit', 'CarModels.h'))[1])
        self.assertEqual(count, len(models()))
        # the garage saves the index: the first four never move
        self.assertEqual(list(models())[:4], ['SM_Car_Hatchback', 'SM_Car_City_Tall', 'SM_Car_SUV', 'SM_Car_Police'])

    def test_every_field_is_known_to_the_code(self):
        header = read(*CPP, 'Player', 'CarSpecs.h')
        for name, row in specs().items():
            for field in row:
                self.assertRegex(header, r'\b{} ?[;=]'.format(field), name)
            for field in FIELDS + ('It', 'En', 'Traffic'):
                self.assertIn(field, row, name)
            self.assertIn(row['Drive'], ('Rear', 'Front', 'All'))
            self.assertTrue(0.7 <= float(row['Grip']) <= 1.3 and 0.6 <= float(row['Brakes']) <= 1.4, name)

    def test_no_two_cars_drive_the_same(self):
        seen = {}
        for name, row in specs().items():
            key = tuple(row[f] for f in FIELDS)
            self.assertNotIn(key, seen, '{} drives like {}'.format(name, seen.get(key)))
            seen[key] = name

    def test_models_are_exported(self):
        for name in models():
            for suffix in ('', '_Body'):
                self.assertTrue(os.path.exists(os.path.join(ROOT, 'art', 'exports', 'Vehicles', name + suffix + '.fbx')), name)

    def test_wheels_where_the_generator_put_them(self):
        source = read('art', 'tools', 'build_cars_turin.py')
        made = re.findall(r"model\('(SM_Car_\w+)', '\w+', \(L, ([\d.]+), [\d.]+\), ([\d.]+), ([\d.]+), ([\d.]+),", source)
        lengths = [float(x) for x in re.findall(r'^    L, w = ([\d.]+),', source, re.M)]
        self.assertEqual(len(made), 7)
        for (name, width, base, front, radius), length in zip(made, lengths):
            axle = length / 2 - float(front)
            wanted = [axle, axle - float(base), float(width) / 2 - 0.115, float(radius), length / 2]
            for a, b in zip(models()[name], wanted):
                self.assertAlmostEqual(a, b * 100, delta=0.6, msg=name)


class SportAndBus(unittest.TestCase):
    """The models with an inside: art/tools/build_car_sport.py and build_bus.py."""

    def report(self, name):
        return {a['asset']: a for a in json.loads(read('art', 'qa', name + '.json'))}

    def test_exported_with_their_panes(self):
        for name in ('SM_Car_Sport', 'SM_Car_Sport_Body', 'SM_Car_Sport_Glass', 'SM_GTT_Bus', 'SM_GTT_Bus_Body', 'SM_GTT_Bus_Glass', 'SM_GTT_Bus_Leaf'):
            self.assertTrue(os.path.exists(os.path.join(ROOT, 'art', 'exports', 'Vehicles', name + '.fbx')), name)
        apart = re.findall(r"'(\w+)'", re.search(r'^SEE_THROUGH = \((.*?)\)', read('unreal', 'scripts', 'import_art.py'), re.M | re.S)[1])
        for asset in list(self.report('A6_Bus').values()) + list(self.report('A6_Car_Sport').values()):
            # see-through slots only on the meshes that import_art.py keeps out of Nanite
            self.assertEqual('M_Shop_Glass' in asset['materials'], asset['asset'] in apart, asset['asset'])

    def test_sport(self):
        source = read('art', 'tools', 'build_car_sport.py')
        made = re.search(r"model\('SM_Car_Sport', '(\w+)', \(L, ([\d.]+), [\d.]+\), ([\d.]+), ([\d.]+), ([\d.]+),", source)
        length = float(re.search(r'^    L, w = ([\d.]+),', source, re.M)[1])
        for asset in ('SM_Car_Sport', 'SM_Car_Sport_Body'):
            self.assertEqual(self.report('A6_Car_Sport')[asset]['materials'][0], made[1])
        width, base, front, radius = (float(x) for x in made.groups()[1:])
        axle = length / 2 - front
        if 'SM_Car_Sport' in models():  # the code does not have to know it yet
            for a, b in zip(models()['SM_Car_Sport'], [axle, axle - base, width / 2 - 0.115, radius, length / 2]):
                self.assertAlmostEqual(a, b * 100, delta=0.6)

    def test_bus_doors_and_wheels(self):
        source = read('art', 'tools', 'build_bus.py')
        doors = [float(x) * 100 for x in re.search(r'^DOORS, .* = \(([^)]*)\)', source, re.M)[1].split(',')]
        code = re.search(r'BusDoors\[\] = \{([^}]*)\}', read(*CPP, 'Transit', 'CityTraffic.cpp'))
        if code:
            for a, b in zip([float(x.strip().rstrip('f')) for x in code[1].split(',')], doors):
                self.assertAlmostEqual(a, b, delta=0.1)
        front, rear, track, radius, half = models()['SM_GTT_Bus']
        r, back, ahead = re.search(r'^RADIUS, AXLES, TRACK = ([\d.]+), \((-[\d.]+), ([\d.]+)\)', source, re.M).groups()
        for a, b in ((radius, r), (rear, back), (front, ahead), (track, 2.55 / 2 - 0.17), (half, 6)):
            self.assertAlmostEqual(a, float(b) * 100, delta=0.1)
        self.assertEqual(self.report('A6_Bus')['SM_GTT_Bus_Leaf']['size_blender_m'][1:], [0.62, 2.06])


class Trees(unittest.TestCase):
    def test_same_shares_in_the_game_and_in_the_generator(self):
        rows = re.findall(r'Add\(TEXT\("(\w+)"\), ([\d.]+)f, \{(.*?)\}\)', read(*CPP, 'City', 'CityProps.cpp'))
        game = {genus: float(share) for genus, share, _m in rows if float(share) > 0}
        self.assertEqual(game, street_scene.CITY_TREES)
        for _genus, _share, names in rows:
            for name in re.findall(r'SM_Tree_\w+', names):
                self.assertTrue(os.path.exists(os.path.join(ROOT, 'art', 'exports', 'Trees', name + '.fbx')), name)

    def test_streets_of_known_species(self):
        names = {s['name'] for s in json.loads(read('unreal', 'import', 'santa_rita_data.json'))['roadGraph']['streets']}
        for street, species in street_scene.STREET_TREES.items():
            self.assertIn(street, names)
            for one in filter(None, species):
                self.assertIn(one, street_scene.TREES)


if __name__ == '__main__':
    unittest.main()
