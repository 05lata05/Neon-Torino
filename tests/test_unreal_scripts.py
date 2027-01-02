"""Runs unreal/scripts/update_all.py (build_level.py, import_art.py, import_people.py) twice against tests/fake_unreal.py."""
import json
import re
import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import fake_unreal as fake  # noqa: E402 (puts itself in sys.modules as `unreal`)


class UpdateAllTest(unittest.TestCase):
    def test_runs_and_changes_nothing_the_second_time(self):
        script = str(ROOT / 'unreal' / 'scripts' / 'update_all.py')
        runpy.run_path(script, run_name='__main__')
        errors = [m for level, m in fake.LOG if level == 'ERROR']
        self.assertEqual(errors, [])
        pointers = any('Git LFS pointer' in m for _l, m in fake.LOG)  # CI may check out without the large files
        landmarks = json.loads((ROOT / 'art' / 'placements.json').read_text(encoding='utf-8'))['landmarks']
        labels = {n for n in landmarks} | {f'{n}_Copy{i + 2}' for n, l in landmarks.items() for i in range(len(l.get('copies', ())))}
        hides = {l['hides'] for l in landmarks.values() if l.get('hides')}
        problems = [m for level, m in fake.LOG if level == 'WARN' and 'Git LFS pointer' not in m]
        if not pointers:
            self.assertEqual(problems, [])
            placed = {a.label for a in fake.ACT if getattr(a, 'folder', '') == 'Landmarks'}
            self.assertEqual(placed, labels)
            hidden = {a.label for a in fake.ACT if a._props.get('hidden')}
            volumes = {a.label for a in fake.ACT if getattr(a, 'folder', '') == 'SantaRita' and any(re.fullmatch(h + r'(_-?\d+)+', a.label) for h in hides)}
            self.assertEqual(hidden, volumes)
            self.assertGreaterEqual(len(hidden), len(hides))
            bodies = [m for path, m in fake.A.items() if '/SM_Car_' in path and path.endswith('_Body')]
            self.assertEqual({m.get_editor_property('allow_cpu_access') for m in bodies}, {True})  # Player/CarDents reads them
        assets, actors = len(fake.A), len(fake.ACT)
        # a mesh that the city no longer has, on an actor that World Partition has not loaded: it must go
        old = fake.StaticMesh('Trees_0_0')
        fake.A['/Game/SantaRita/santa_rita/StaticMeshes/Trees_0_0'] = old
        ghost = fake.SMA('actor')
        ghost.set_actor_label('Trees_0_0')
        ghost.set_folder_path('SantaRita')
        ghost.set_editor_property('unloaded', True)
        fake.ACT.append(ghost)
        assets += 1
        fake.LOG.clear()
        runpy.run_path(script, run_name='__main__')
        self.assertNotIn(ghost, fake.ACT)
        self.assertEqual((len(fake.A), len(fake.ACT)), (assets, actors))
        summary = [m for _l, m in fake.LOG if m.startswith('Art imported')]
        self.assertIn('(0 re-imported)', summary[0])
        self.assertIn('0 textures re-imported', summary[0])
        self.assertIn('People: nothing changed', [m for _l, m in fake.LOG])


if __name__ == '__main__':
    unittest.main()
