"""Data of the schools, gardens and sports grounds of Santa Rita, for build_schools.py, build_gardens.py, build_sport.py.

    python art/tools/study_places.py <folder with the OSM tiles of tools/fetch_osm.py> <empty folder for the aerial photos> [public]

Writes art/refs/Santa_Rita_Places/places.json: for every place its outline, buildings, paths, pitches, walls and small
things, all from OpenStreetMap (ODbL), in metres [east, south] from the export's origin; `trees` are [east, south, radius of
the crown] read on the aerial photo of Regione Piemonte (2010, looked at, not kept) by the function written for Piazza d'Armi: about
1 m of error, two close crowns may count as one, and trees planted or felled after 2010 are not seen. Trees mapped in
OpenStreetMap win over those of the photo. Needs numpy and Pillow, not Blender.
"""
import glob
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study_piazza_armi as armi  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / 'refs' / 'Santa_Rita_Places' / 'places.json'
# name: OSM ways of the outline (several: one place of more parts)
SCHOOLS = dict(
    Sinigaglia=['860414963'], Lindgren=['863908356'], Cefalonia=['253035251'], Don_Milani=['370435830'], Munari=['466886543'],
    Ada_Negri=['367967850'], Chiovini=['859854877'], Melo_Fiorito=['253036895'], Violetta_Parra=['370436115'], Casalegno=['370435829'],
    Colombatto_Negri=['367967851'], Colombatto=['243356083'], Antonelli=['815523248'], Cavour=['859215053'], Mazzini=['858864692'],
    Buddies=['815671121'], Consolatrice=['799304797'], Collodi=['174943522'], Nicholas_Green=['242926781'], Domenicane=['1459836420'],
    Arborea=['861522967'], Cottini=['846112873'])
GARDENS = dict(
    Novo=['190471810'], Montu=['106512417'], Atleti_Azzurri=['87776955'], Demarchi=['87776951'], Luria=['48765726'], Pajetta=['56250537'],
    Morvillo=['243356957'], Baratti=['106333266'], Ferrarotti=['466175070'], Centro_Ada_Negri=['759194439'], Compans=['612874345'],
    Via_Gaidano=['104200718'], Via_Dina_West=['846112875'], Via_Dina=['846112874'], Osoppo=['466175067'], Rovereto=['466175069'],
    Acciarini=['182810976'], Largo_Tirreno=['107161646'])
SPORT = dict(
    Osoppo_Pitch=['122455822'], Osoppo_Futsal=['305071206'], Osoppo_Skating=['1126470600'], Osoppo_Bowls=['1503356183'], Reale_Mutua=['287706740'],
    Santa_Rita_Pitches=['252850307', '304926005', '304926006', '304926003', '304926004'], Agnelli=['861316389'],
    Caprera=['151216651', '860988474'], Madonna_Rose_Pitch=['191379107'], Skating_Natale_Re=['914614317'], Hall_Agnelli=['251046220'])
PUBLIC = dict(Teatro_Ragazzi=['190471280'], Riberi=['111817604'])
THINGS = ('natural', 'amenity', 'leisure', 'playground', 'barrier', 'entrance', 'tourism', 'historic', 'man_made', 'highway')


def inside(p, ring):
    odd = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            odd = not odd
    return odd


def edge(p, ring):
    return min(armi_dist(p, a, b) for a, b in zip(ring, ring[1:] + ring[:1]))


def armi_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def read(folder):
    nodes, ways, rels = {}, {}, []
    for f in glob.glob(str(Path(folder) / 'tile_*.osm')):
        for e in ET.parse(f).getroot():
            t = {x.get('k'): x.get('v') for x in e.findall('tag') if x.get('k') not in ('source', 'created_by')}
            if e.tag == 'node':
                p = ((float(e.get('lon')) - 7.6282) * 78653.96734960107 - 1468, (45.0571 - float(e.get('lat'))) * 111132 - 1174)
                nodes[e.get('id')] = ((round(p[0], 2), round(p[1], 2)), t)
            elif e.tag == 'way':
                ways[e.get('id')] = ([x.get('ref') for x in e.findall('nd')], t)
            elif e.tag == 'relation' and 'building' in t:
                rels.append(([m.get('ref') for m in e.findall('member') if m.get('role') == 'outer'], t))
    for refs, t in rels:  # a building with courtyards: its outer ring carries the tags
        for r in refs:
            if r in ways:
                ways[r][1].update(t)
    return nodes, ways


def main():
    nodes, ways = read(sys.argv[1])
    photos = Path(sys.argv[2])
    line = {i: [nodes[n][0] for n in refs if n in nodes] for i, (refs, t) in ways.items()}
    result = {}
    # `public` as third argument: only the public places, in a file of their own (build_public_places.py)
    public = 'public' in sys.argv[3:]
    out = OUT.with_name('public_places.json') if public else OUT
    for kind, places in ((('public', PUBLIC),) if public else (('schools', SCHOOLS), ('gardens', GARDENS), ('sport', SPORT))):
        for name, ids in places.items():
            rings = [line[i][:-1] for i in ids]
            near = lambda p, m: any(inside(p, r) or edge(p, r) < m for r in rings)  # noqa: E731
            d = dict(kind=kind, name=next((ways[i][1]['name'] for i in ids if 'name' in ways[i][1]), name), osm=ids, outline=rings,
                     tags=ways[ids[0]][1], buildings=[], paths=[], areas=[], walls=[], things=[], trees=[])
            for i, (refs, t) in ways.items():
                pts = line[i]
                if len(pts) < 2 or i in ids and kind != 'sport' or not any(near(p, 1.5) for p in pts):
                    continue
                entry = [i, pts, t]
                if 'building' in t or 'building:part' in t:
                    mid = [sum(p[k] for p in pts[:-1]) / (len(pts) - 1) for k in (0, 1)]
                    if near(mid, 1.0):
                        d['buildings'].append(entry)
                elif t.get('barrier'):
                    d['walls'].append(entry)
                elif t.get('highway') in ('footway', 'path', 'pedestrian', 'cycleway', 'service', 'steps', 'track'):
                    d['paths'].append(entry)
                elif t.get('leisure') or t.get('landuse') or t.get('natural') or t.get('amenity') == 'parking':
                    if t.get('landuse') not in ('residential', 'commercial', 'industrial'):
                        d['areas'].append(entry)
            for i, (p, t) in nodes.items():
                if any(k in t for k in THINGS) and near(p, 2.0):
                    d['things'].append([i, p, t])
            mapped = [[*p, 3.0] for _i, p, t in d['things'] if t.get('natural') == 'tree']
            pts = [p for r in rings for p in r]
            armi.BOX = (min(p[0] for p in pts) - 6, min(p[1] for p in pts) - 6, max(p[0] for p in pts) + 6, max(p[1] for p in pts) + 6)
            armi.BOX = tuple(int(math.floor(v)) for v in armi.BOX)
            folder = photos / name
            folder.mkdir(parents=True, exist_ok=True)
            try:
                seen = armi.crowns(folder)
            except Exception as e:  # noqa: BLE001 (the photo service is sometimes down: the place still has OSM's trees)
                print('no photo for', name, e)
                seen = []
            solid = [e[1] for e in d['buildings']]
            for x, y, r in seen:
                p = (x, y)
                if near(p, -0.0) and not any(inside(p, b[:-1]) or edge(p, b[:-1]) < 1.5 for b in solid) and all(math.dist(p, m[:2]) > 4 for m in mapped):
                    d['trees'].append([round(x, 1), round(y, 1), round(r, 1)])
            d['trees'] = [[round(v, 1) for v in m] for m in mapped] + d['trees']
            result[name] = d
            print('{:20s} {:3d} buildings {:3d} paths {:3d} areas {:3d} things {:3d} trees'.format(
                name, *(len(d[k]) for k in ('buildings', 'paths', 'areas', 'things', 'trees'))))
    out.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')).replace('},"', '},\n"') + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
