"""Keeps the C++ of the game easy to grow (unreal/NeonTorino/Source): the rules are in unreal/README.md, "Finding your way in the code".
Run: python -m unittest tests.test_game_code
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CODE = ROOT / 'unreal/NeonTorino/Source/NeonTorino'
FILES = {p: p.read_text(encoding='utf-8', errors='replace') for p in sorted(CODE.rglob('*')) if p.suffix in ('.h', '.cpp') and 'Variant_' not in str(p)}
MANY = {'AGttTram', 'ANeonTorinoPawn', 'AStaticMeshActor', 'AActor'}  # actors of which there are many
LONGEST = 1700  # lines: a file that gets there has more than one subject


def code(text):
    """Without the comments."""
    return re.sub(r'//[^\n]*|/\*.*?\*/', '', text, flags=re.S)


class GameCode(unittest.TestCase):
    def test_files_found(self):
        self.assertGreater(len(FILES), 80)

    def test_no_zone_in_the_code(self):
        bad = [p.name for p, text in FILES.items() if p.stem != 'CityData' and re.search(r'santa_?rita', code(text), re.I)]
        self.assertEqual(bad, [], 'names of files and level belong to City/CityData')

    def test_systems_found_in_one_way(self):
        bad = [(p.name, c) for p, text in FILES.items() for c in re.findall(r'TActorIterator<(\w+)>', code(text)) if c not in MANY]
        self.assertEqual(bad, [], 'use FindSystem of City/CitySystems.h')

    def test_files_of_one_subject(self):
        bad = [(p.name, text.count('\n')) for p, text in FILES.items() if text.count('\n') > LONGEST]
        self.assertEqual(bad, [], 'split it by subject, as Transit/CityTraffic')

    def test_every_system_is_in_the_guide(self):
        systems = re.findall(r'Begin<A(\w+)>\(InWorld\)', FILES[CODE / 'Transit/TransitSubsystem.cpp'])
        guide = (ROOT / 'unreal/README.md').read_text(encoding='utf-8')
        self.assertGreater(len(systems), 20)
        self.assertEqual([s for s in systems if not re.search(r'`\w+/{}`'.format(s), guide)], [])


if __name__ == '__main__':
    unittest.main()
