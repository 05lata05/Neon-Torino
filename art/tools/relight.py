"""Writes again the lamps, the furniture that is a model of its own and who sits there of the schools, the gym of the CRAL, the theatre and the hospital in art/placements.json, without
exporting the models: for when only these change.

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
    """(model, frame, house, how many lamps always shine, props), one at a time."""
    for name in schools.SCHOOLS:
        a, _fit, h, f, trees, _gates = schools.build(name)
        who = schools.people(name)
        yield a.name, f, h, schools.MOST_LIT, dict(instances=h.instances(f, trees, **who), stands=h.stands(f, **who))
    a, _fit, h, f, _b = air.build('Reale_Mutua').hall()
    yield a.name, f, h, 12, dict(instances=h.instances(f, number=40))
    a, _fit, h, f = public.theatre()
    yield a.name, f, h, 24, dict(instances=h.instances(f, number=41), stands=h.stands(f, number=41))
    for name in (*public.ROW1, *public.ROW2):
        a, _fit, h, f, _far = public.pavilion(name)
        yield a.name, f, h, 14, dict(instances=h.instances(f, number=42 + 'ABCDEF'.index(name)))
    a, _fit, h, f = public.chapel()
    yield a.name, f, h, 10, dict(instances=h.instances(f))


def main():
    path = nt.ART / 'placements.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    nt.reset()
    for name, f, h, most, props in buildings():
        rows = kit.lit(f, h.lamps, most)
        print('  {:28s} {:3d} lamps, {} only when near'.format(name, len(rows), sum(len(r) > 5 for r in rows)))
        data['props'][name].update(props, lights=rows)
        nt.reset()
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
