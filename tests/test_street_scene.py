"""Checks of the street scene layout (tools/street_scene.py): up to date with its data, nothing in the way of trams."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import street_scene  # noqa: E402


class StreetSceneTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = street_scene.SCATTER.read_text(encoding='utf-8')
        cls.scene = json.loads(street_scene.SCENE.read_text(encoding='utf-8'))
        cls.result = street_scene.layout(cls.scene)
        cls.after = street_scene.SCATTER.read_text(encoding='utf-8')
        street_scene.SCATTER.write_text(cls.before, encoding='utf-8')

    def test_scatter_file_is_up_to_date(self):
        self.assertTrue(self.before == self.after, 'run python3 tools/street_scene.py --layout')

    def test_every_model_and_paint_exists(self):
        for key in self.result['instances']:
            model, _, paint = key.partition('|')
            folder = 'Vehicles' if model.startswith('SM_Car') else 'Trees' if model.startswith('SM_Tree') else 'Props'
            self.assertTrue((ROOT / 'art/exports' / folder / (model + '.fbx')).is_file(), model)
            if paint:
                self.assertTrue((ROOT / 'art/textures' / paint).is_dir(), paint)

    def test_parked_cars_leave_the_trams_free(self):
        tracks = street_scene.Segments()
        for line in json.loads(street_scene.GAMEPLAY.read_text(encoding='utf-8'))['tramTracks']:
            for a, b in zip(line, line[1:]):
                tracks.add(a, b, 0, None)
        cars = [p for k, v in self.result['instances'].items() if k.startswith('SM_Car') for p in v]
        self.assertGreater(len(cars), 10000)
        # half a tram (1.2 m) + half a car (0.9 m)
        near = [p for p in cars if any(street_scene.seg_dist(p, a, b) < 2.1 for a, b, _w, _o in tracks.near(p))]
        self.assertEqual(near, [])


if __name__ == '__main__':
    unittest.main()
