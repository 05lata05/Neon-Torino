"""The people of the streets and schools: the C++ that moves them, the Blender generators and the exports agree.

    python tests/test_people.py
"""
import ast
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return f.read()


CPP = read('unreal', 'NeonTorino', 'Source', 'NeonTorino', 'City', 'WalkingBody.cpp')
HEADER = read('unreal', 'NeonTorino', 'Source', 'NeonTorino', 'City', 'WalkingBody.h')
CHILDREN = read('art', 'tools', 'build_children.py')


def table(name):
    return [float(x.strip().rstrip('f')) for x in re.search(name + r'(?:\[\w+\])? = \{([^}]+)\}', CPP).group(1).split(',')]


def constant(names):
    return ast.literal_eval(re.search('^' + re.escape(names) + r' = ([^#\n]+)', CHILDREN, re.M).group(1).strip())


class People(unittest.TestCase):
    def test_every_look_has_its_five_exports(self):
        names = re.findall(r'TEXT\("(SM_Person_\w)"\)', CPP)
        adults, first, children = (int(re.search(n + r' = (\d+)', HEADER).group(1)) for n in ('NumLooks', 'FirstChild', 'NumChildren'))
        self.assertEqual(first, adults)
        self.assertEqual(names, ['SM_Person_' + chr(ord('A') + i) for i in range(adults + children)])
        self.assertEqual(len(table('PersonHeights')), len(names))
        self.assertEqual(len(table('ShoulderSides')), len(names))
        for name in names:
            for part in ('', '_Leg', '_Shin', '_Arm', '_Forearm'):
                self.assertTrue(os.path.exists(os.path.join(ROOT, 'art', 'exports', 'People', name + part + '.fbx')), name + part)

    def test_joints_of_the_children(self):
        hip, shoulder = constant('HIP, SHOULDER')
        thigh, upper, fore = constant('THIGH, UPPER, FORE')
        mine = [hip[0], hip[1], shoulder[1], thigh, upper, fore + 0.09]
        for a, b in zip(table('ChildJoints'), mine, strict=True):
            self.assertAlmostEqual(a, b * 100, places=3)
        self.assertEqual(table('ShoulderSides')[8:], [shoulder[0] * 100] * 4)
        self.assertEqual(table('PersonHeights')[8:], [constant('HEIGHT') * 100] * 4)

    def test_height_of_the_children(self):
        for row in json.loads(read('art', 'qa', 'A6_Children.json')):
            if re.fullmatch(r'SM_Person_\w', row['asset']):
                self.assertAlmostEqual(row['bottom_m'] + row['size_blender_m'][2], constant('HEIGHT'), delta=0.02)


if __name__ == '__main__':
    unittest.main()
