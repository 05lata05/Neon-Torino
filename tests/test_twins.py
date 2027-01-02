"""Tests of art/tools/twins.py: outlines that are the same building turned and moved (runs without Blender)."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'art' / 'tools'))
import twins  # noqa: E402

SHAPE = [(0, 0), (20, 0), (20, 8), (9, 8), (9, 14), (0, 14)]


def moved(ring, degrees, by):
    return [tuple(a + b for a, b in zip(twins.turned(p, math.radians(degrees)), by)) for p in ring]


class TwinsTest(unittest.TestCase):
    def test_a_copy_follows_the_outline(self):
        at, front = (10, 7), (0.0, 1.0)
        for degrees in (0, 37, 90, 180, 251):
            other = moved(SHAPE, degrees, (300, -50))
            where, looks = twins.copy_of(SHAPE, at, front, other[2:] + other[:2])
            for got, wanted in ((where, moved([at], degrees, (300, -50))[0]), (looks, twins.turned(front, math.radians(degrees)))):
                for g, w in zip(got, wanted):
                    self.assertAlmostEqual(g, w, delta=0.02)

    def test_the_other_way_round_is_the_same_ring(self):
        self.assertLess(twins.fit(SHAPE, SHAPE[::-1])[0], 0.01)

    def test_another_shape_or_a_mirrored_one_is_refused(self):
        for other in ([(0, 0), (20, 0), (20, 14), (0, 14)], [(-x, y) for x, y in SHAPE]):
            with self.assertRaises(ValueError):
                twins.copy_of(SHAPE, (10, 7), (0, 1), other)

    def test_groups_tell_mirrored_buildings(self):
        rows = [dict(outline=r, levels=5, osm=n) for n, r in
                (('a', SHAPE), ('b', moved(SHAPE, 20, (60, 0))), ('c', [(-x - 60, y) for x, y in SHAPE]), ('far', moved(SHAPE, 0, (900, 0))))]
        (shaped, group), = twins.groups(rows)
        self.assertTrue(shaped)
        self.assertEqual({b['osm'] for b, _m in group}, {'a', 'b', 'c'})
        self.assertIn(sum(m for _b, m in group), (1, 2))  # seen from the first one


if __name__ == '__main__':
    unittest.main()
