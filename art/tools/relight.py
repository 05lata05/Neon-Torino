"""Writes again the lamps of the schools, the gym of the CRAL, the theatre and the hospital in art/placements.json, without
exporting the models: for when only the lamps change.

    blender -b --python art/tools/relight.py
    npm run unreal; python tools/street_scene.py --layout
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_open_air as air  # noqa: E402
import build_public_places as public  # noqa: E402
import build_schools as schools  # noqa: E402
import nt_art as nt  # noqa: E402
import places_kit as kit  # noqa: E402


def buildings():
    """(model, frame, lamps, how many always shine), one at a time."""
    for name in schools.SCHOOLS:
        a, _fit, h, f, *_ = schools.build(name)
        yield a.name, f, h.lamps, schools.MOST_LIT
    a, _fit, h, f, _b = air.build('Reale_Mutua').hall()
    yield a.name, f, h.lamps, 12
    a, _fit, h, f = public.theatre()
    yield a.name, f, h.lamps, 24
    for name in (*public.ROW1, *public.ROW2):
        a, _fit, h, f, _far = public.pavilion(name)
        yield a.name, f, h.lamps, 14
    a, _fit, h, f = public.chapel()
    yield a.name, f, h.lamps, 10


def main():
    path = nt.ART / 'placements.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    nt.reset()
    for name, f, lamps, most in buildings():
        rows = kit.lit(f, lamps, most)
        print('  {:28s} {:3d} lamps, {} only when near'.format(name, len(rows), sum(len(r) > 5 for r in rows)))
        data['props'][name]['lights'] = rows
        nt.reset()
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
