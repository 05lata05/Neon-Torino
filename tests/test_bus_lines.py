"""Checks of the bus lines (tools/bus_lines.py): every path holds together on the present road graph, every stop is beside it."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import bus_lines  # noqa: E402


class BusLinesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = json.loads(Path(bus_lines.GAME).read_text(encoding='utf-8'))
        cls.file = json.loads(Path(bus_lines.OUT).read_text(encoding='utf-8'))
        cls.nodes = cls.game['roadGraph']['nodes']
        cls.edges = {(a, b) for a, b, _ in cls.game['roadGraph']['edges']}

    def test_made_for_this_road_graph(self):
        graph = {k: len(self.game['roadGraph'][k]) for k in ('nodes', 'edges')}
        self.assertEqual(self.file['roadGraph'], graph, 'run python3 tools/bus_lines.py')

    def test_paths_are_whole_and_never_turn_round(self):
        for line in self.file['lines']:
            path, name = line['nodes'], f"{line['ref']} to {line['to']}"
            self.assertTrue(all(e in self.edges for e in zip(path, path[1:])), name + ': broken path')
            self.assertTrue(all(a != c for a, c in zip(path, path[2:])), name + ': turns round')
            length = sum(math.dist(self.nodes[a], self.nodes[b]) for a, b in zip(path, path[1:]))
            self.assertAlmostEqual(length, line['metres'], delta=1)
            self.assertGreaterEqual(length, bus_lines.MIN_LENGTH - 1)

    def test_stops_are_beside_the_path_in_order(self):
        poles = {}
        for s in self.game['busStops']:
            poles.setdefault(s['name'], []).append(s['position'])
        for line in self.file['lines']:
            name, path = f"{line['ref']} to {line['to']}", [self.nodes[n] for n in line['nodes']]
            self.assertTrue(line['stops'], name + ': no stops')
            places = [(step, along) for step, along, _ in line['stops']]
            self.assertEqual(places, sorted(set(places)), name)
            for step, along, stop in line['stops']:
                a, b = path[step], path[step + 1]
                length = math.dist(a, b)
                self.assertLessEqual(along, length + 0.1)
                p = [a[k] + (b[k] - a[k]) * along / length for k in (0, 1)]
                self.assertLess(min(math.dist(p, q) for q in poles[stop]), bus_lines.STOP_SIDE + 0.2, f'{name}: {stop}')

    def test_hours_and_sign(self):
        for line in self.file['lines']:
            self.assertTrue(any(line['hours'].values()), line['ref'])
            for spans in line['hours'].values():
                self.assertTrue(all(0 <= a < b <= 30 for a, b in spans), line['ref'])
            self.assertIn(len(line['sign']), (1, 2))
            self.assertTrue(all(line['sign']), line['ref'])

    def test_opening_hours(self):
        self.assertEqual(bus_lines.service('Mo-Sa 04:30-00:30; Su,PH off'),
                         {'weekday': [[4.5, 24.5]], 'saturday': [[4.5, 24.5]], 'sunday': []})
        self.assertEqual(bus_lines.service('05:00-20:00')['sunday'], [[5.0, 20.0]])
        self.assertEqual(bus_lines.service('Mo-Fr 06:00-08:00,18:00-20:00; Sa 07:00-09:00')['weekday'], [[6.0, 8.0], [18.0, 20.0]])
        self.assertIsNone(bus_lines.service(None))


if __name__ == '__main__':
    unittest.main()
