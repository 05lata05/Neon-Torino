"""Tests of art/tools/facade_parts.py, the words that describe a front (runs without Blender)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'art' / 'tools'))
from facade_parts import FINISHES, PARTS, WALLS, bays  # noqa: E402


class FacadePartsTest(unittest.TestCase):
    def test_width_wall_and_times(self):
        plain, *pair = bays('window balcony_bars_white/3.1:w*2', window=1.0)
        self.assertEqual(plain[:3], ('W', PARTS['window'][1], None))
        self.assertEqual(plain[3]['window'], 1.0)  # what the block asks for wins
        self.assertEqual([b[:3] for b in pair], [('B', 3.1, WALLS['w'])] * 2)

    def test_an_unknown_word_is_refused(self):
        for word in ('balcony_gold', 'window:z', 'window/wide', 'Window'):
            with self.assertRaises(ValueError):
                bays(word)

    def test_materials_are_in_the_contract(self):
        contract = (Path(__file__).resolve().parents[1] / 'art' / 'ASSETS.md').read_text(encoding='utf-8')
        styles = [p[2] for p in PARTS.values()] + list(FINISHES.values())
        used = {v for s in styles for v in s.values() if isinstance(v, str) and v.startswith('M_')} | set(WALLS.values())
        self.assertEqual([m for m in sorted(used) if f'`{m}`' not in contract], [])


if __name__ == '__main__':
    unittest.main()
