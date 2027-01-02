"""Checks of the street scene layout (tools/street_scene.py): up to date with its data, nothing in the way of trams."""
import json
import math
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
            folder = 'Vehicles' if model.startswith('SM_Car') else 'Trees' if model.startswith(('SM_Tree', 'SM_Hedge', 'SM_Reeds')) else 'Rooms' if model.startswith('SM_Room') else 'Props'
            self.assertTrue((ROOT / 'art/exports' / folder / (model + '.fbx')).is_file(), model)
            if paint:
                self.assertTrue((ROOT / 'art/textures' / paint).is_dir(), paint)

    def test_only_trees_past_the_edge_of_the_map(self):
        """The city has no streets there; a few things line the avenues and tram lines that leave it."""
        west, north, east, south = json.loads((ROOT / 'data/torino.json').read_text(encoding='utf-8'))['clip']
        ring = (street_scene.read_strips() or {'ring': [(0, 0)]})['ring']
        ox, oy = self.scene['coordinates']['originMapMetres']
        past = [(k, p) for k, v in self.result['instances'].items() if not k.startswith('SM_Tree')
                for p in v if not (west <= p[0] + ox <= east and north <= p[1] + oy <= south) and not street_scene.in_ring((p[0] + ox, p[1] + oy), ring)]
        self.assertLess(len(past), 5000)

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

    def test_street_lamps_stand_clear(self):
        """Lamps light the whole district and none stands in a parked car or on the tram tracks."""
        lamps = self.result['instances']['SM_Lamp_Turin_A']
        self.assertGreater(len(lamps), 2200)
        cars = street_scene.Grid()
        for key, places in self.result['instances'].items():
            if key.startswith('SM_Car'):
                for p in places:
                    if len(p) < 5 or p[4] > -1:
                        cars.add(p[:2], 0.8)
        self.assertEqual([p for p in lamps if not cars.free(p[:2], 0.1)], [])
        tracks = street_scene.Segments()
        for line in json.loads(street_scene.GAMEPLAY.read_text(encoding='utf-8'))['tramTracks']:
            for a, b in zip(line, line[1:]):
                tracks.add(a, b, 0, None)
        near = [p for p in lamps if any(street_scene.seg_dist(p, a, b) < 1.4 for a, b, _w, _o in tracks.near(p))]
        self.assertEqual(near, [])

    def test_streets_leave_room_to_drive(self):
        """At every point of every street a car (2 m) passes between the parked ones, with 40 cm to spare per side."""
        cars = street_scene.Grid()
        for key, places in self.result['instances'].items():
            if key.startswith('SM_Car'):
                for e, s, angle, *more in places:
                    if len(more) > 1 and more[1] < -1:
                        continue  # in an underground garage
                    c, n = math.cos(math.radians(angle)), math.sin(math.radians(angle))
                    for k in (-1.35, 0, 1.35):
                        cars.add((e + c * k, s + n * k), 0.95)
        graph = json.loads(street_scene.GAMEPLAY.read_text(encoding='utf-8'))['roadGraph']
        blocked, total = [], 0
        for i, j, k in graph['edges']:
            a, b, street = graph['nodes'][i], graph['nodes'][j], graph['streets'][k]
            length = math.dist(a, b)
            reach = street_scene.road_width(street['class'], street['lanes'] or 0) / 2 - 1.0
            for q in range(int((length - 12) / 3)):
                d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
                x, y = a[0] + d[0] * (6 + 3 * q), a[1] + d[1] * (6 + 3 * q)
                total += 1
                if not any(cars.free((x - d[1] * reach * o / 6, y + d[0] * reach * o / 6), 1.4) for o in range(-6, 7)):
                    blocked.append((street['name'], round(x), round(y)))
        self.assertGreater(total, 10000)
        self.assertEqual(blocked, [])

    def test_people_cross_at_the_zebras(self):
        """Every way across a street goes from a sidewalk over zebras to another one, each straight piece short enough."""
        zebras, walks = self.result['zebras'], self.result['walks']
        self.assertGreater(len(self.result['crossings']), 900)
        graph = json.loads(street_scene.GAMEPLAY.read_text(encoding='utf-8'))['roadGraph']

        def on_walk(walk, side, along):
            i, j, *offsets = walks[walk]
            a, b, o = graph['nodes'][i], graph['nodes'][j], offsets[0 if side > 0 else 1]
            length = math.dist(a, b)
            self.assertGreater(o, 0)
            self.assertLessEqual(along, length + 0.1)
            d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            return a[0] + d[0] * along - d[1] * o * side, a[1] + d[1] * along + d[0] * o * side
        for a, side, along, b, other, there, path in self.result['crossings']:
            at = on_walk(a, side, along)
            for z, out in path:
                x, y, angle, width, _lit = zebras[z]
                right = (-math.sin(math.radians(angle)) * out * (width / 2 + 0.7), math.cos(math.radians(angle)) * out * (width / 2 + 0.7))
                self.assertLess(math.dist(at, (x - right[0], y - right[1])), 16.5)
                at = (x + right[0], y + right[1])
            self.assertLess(math.dist(at, on_walk(b, other, there)), 14.5)


    def test_people_stand_out_of_the_way(self):
        """Who stands still and the tables of the bars are on the sidewalk, off the strip where the others walk, and no door is closed by a table."""
        groups, tables = self.result['groups'], self.result['tables']
        self.assertGreater(len(tables), 250)
        self.assertEqual({g[3] for g in groups}, {0, 1, 2})
        self.assertEqual({g[4] for g in groups if g[3] == 2}, {0, 1, 2, 3})  # every kind of school has a gate
        game = json.loads(street_scene.GAMEPLAY.read_text(encoding='utf-8'))
        graph, roads, strips, tracks = game['roadGraph'], street_scene.Segments(), street_scene.Segments(), street_scene.Segments()
        for i, j, k in graph['edges']:
            street = graph['streets'][k]
            roads.add(graph['nodes'][i], graph['nodes'][j], street_scene.road_width(street['class'], street['lanes'] or 0), None)
        for i, j, *offsets in self.result['walks']:
            a, b = graph['nodes'][i], graph['nodes'][j]
            length = math.dist(a, b)
            x, y = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
            for s, o in zip((1, -1), offsets):
                if o:
                    strips.add((a[0] + x * s * o, a[1] + y * s * o), (b[0] + x * s * o, b[1] + y * s * o), 0, None)
        for line in game['tramTracks']:
            for a, b in zip(line, line[1:]):
                tracks.add(a, b, 0, None)

        def gap(where, p):
            return min((street_scene.seg_dist(p, a, b) - w / 2 for a, b, w, _o in where.near(p)), default=99)
        for p in [g[:2] for g in groups] + [t[:2] for t in tables]:
            self.assertGreater(gap(roads, p), 0.45)
            self.assertGreater(gap(strips, p), 0.7)
            self.assertGreater(gap(tracks, p), 1.8)
        shops = json.loads(street_scene.SHOPS.read_text(encoding='utf-8'))['shops']
        for east, south, _angle, n, _far in tables:
            shop = shops[n]
            self.assertIn(shop['sells'], ('coffee', 'meal', 'cake', 'icecream'))
            x = sum(shop['front']) / 2
            door = [shop['corner'][k] + shop['right'][k] * x + shop['out'][k] * 0.5 for k in (0, 1)]
            self.assertGreater(math.dist((east, south), door), 1.1)


if __name__ == '__main__':
    unittest.main()
