"""The zones of the expansion (data/zones): outlines up to date with the plan, one beside the other, never through a building."""
import json
import unittest

from tools.zone_map import BORDERS, PLAN, inside, problems


def square(x, y, side=1000):
    return [[x, y], [x + side, y], [x + side, y + side], [x, y + side]]


class ZonePlan(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(PLAN.read_text(encoding='utf-8'))
        self.rings = json.loads(BORDERS.read_text(encoding='utf-8'))['zones']

    def test_every_zone_has_its_outline(self):
        self.assertEqual([z['id'] for z in self.plan['zones']], list(self.rings))
        for zone in self.plan['zones']:
            self.assertLessEqual(set(zone['borders']), set(self.plan['lines']), zone['id'])

    def test_the_zones_fit_together(self):
        self.assertEqual(problems(self.rings), [])

    def test_mistakes_are_found(self):
        self.assertEqual(problems({'a': square(3, 3), 'b': square(1003, 3)}), [])
        self.assertEqual(len(problems({'a': square(0, 0), 'over': square(500, 0), 'far': square(9000, 0)})), 2)

    def test_inside(self):
        self.assertTrue(inside((500, 500), square(0, 0)))
        self.assertFalse(inside((1500, 500), square(0, 0)))


if __name__ == '__main__':
    unittest.main()
