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
    rows = re.findall(r'\{TEXT\("(SM_Car_\w+)"\), ([^}]+)\}', read(*CPP, 'Transit', 'CarModels.cpp'))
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
