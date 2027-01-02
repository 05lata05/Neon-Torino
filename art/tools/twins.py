"""Finds buildings with the same outline, so that one model can stand for all of them (`copies` in art/placements.json).

    python art/tools/twins.py            prints the groups and writes art/refs/Santa_Rita_Facades/twins.json

Real data: outlines and floors of OpenStreetMap, from the catalogue (study_facades.py). The same outline does not mean the same
facade: every group must be looked at before it is used. Plain rectangles of the same size are often a coincidence, so they are
kept apart (`shaped` false). Mirrored twins are found too, but a mirrored building needs a model of its own.
"""
import json
import math
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / 'refs' / 'Santa_Rita_Facades'
NEAR = 400.0  # metres: farther apart, they were hardly built together


def area(ring):
    return sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(len(ring))) / 2


def clean(ring, tolerance=0.4):
    """The ring, always turning the same way, without the points that lie on a straight wall."""
    r = [tuple(p) for p in ring]
    if r[0] == r[-1]:
        r.pop()
    if area(r) < 0:
        r.reverse()
    i = 0
    while i < len(r) and len(r) > 4:
        a, b, c = r[i - 1], r[i], r[(i + 1) % len(r)]
        size = math.dist(a, c)
        if size < 0.01 or abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / size < tolerance:
            del r[i]
            i = 0
        else:
            i += 1
    return r


def centre(r):
    x = y = 0.0
    for i in range(len(r)):
        k = r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1]
        x, y = x + (r[i - 1][0] + r[i][0]) * k, y + (r[i - 1][1] + r[i][1]) * k
    return x / 6 / area(r), y / 6 / area(r)


def turned(p, angle):
    return p[0] * math.cos(angle) - p[1] * math.sin(angle), p[0] * math.sin(angle) + p[1] * math.cos(angle)


def longest(r):
    i = max(range(len(r)), key=lambda i: math.dist(r[i - 1], r[i]))
    return math.atan2(r[i][1] - r[i - 1][1], r[i][0] - r[i - 1][0])


def along(r, n=48):
    """n points at the same distance from one another on the ring."""
    step, left, out = sum(math.dist(r[i - 1], r[i]) for i in range(len(r))) / n, 0.0, []
    for i in range(len(r)):
        a, b = r[i - 1], r[i]
        size = math.dist(a, b)
        while left < size:
            out.append((a[0] + (b[0] - a[0]) * left / size, a[1] + (b[1] - a[1]) * left / size))
            left += step
        left -= size
    return out


def distance(p, r):
    best = math.inf
    for i in range(len(r)):
        a, d = r[i - 1], (r[i][0] - r[i - 1][0], r[i][1] - r[i - 1][1])
        t = max(0.0, min(1.0, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / ((d[0] ** 2 + d[1] ** 2) or 1)))
        best = min(best, math.hypot(p[0] - a[0] - t * d[0], p[1] - a[1] - t * d[1]))
    return best


def fit(ring, other):
    """How `ring` lands on `other`: (greatest error in metres, angle in radians, centre of ring, centre of other)."""
    a, b = clean(ring), clean(other)
    ca, cb = centre(a), centre(b)
    a0, b0 = [(x - ca[0], y - ca[1]) for x, y in a], [(x - cb[0], y - cb[1]) for x, y in b]
    start, best = longest(b0) - longest(a0), None
    for half in (0.0, math.pi):
        angle = (start + half + math.pi) % (2 * math.pi) - math.pi
        moved = [turned(p, angle) for p in a0]
        error = max(max(distance(p, b0) for p in along(moved)), max(distance(p, moved) for p in along(b0)))
        if best is None or error < best[0]:
            best = (error, angle, ca, cb)
    return best


def copy_of(ring, at, front, other, limit=1.5):
    """Where a model made for `ring`, standing at `at` and looking at `front`, goes to stand for `other`: (at, front)."""
    error, angle, ca, cb = fit(ring, other)
    if error > limit:
        raise ValueError(f'not a twin: the outlines differ by {error:.1f} m')
    d, f = turned((at[0] - ca[0], at[1] - ca[1]), angle), turned(front, angle)
    return [round(cb[0] + d[0], 2), round(cb[1] + d[1], 2)], [round(f[0], 4), round(f[1], 4)]


def groups(buildings):
    """Groups of twins: lists of (building, mirrored), the first being the one the others are compared with."""
    rows = []
    for b in buildings:
        if b.get('minor') or (b.get('levels') or 0) < 3:
            continue
        r = clean(b['outline'])
        if abs(area(r)) >= 80:
            rows.append((b, r, area(r), sum(math.dist(r[i - 1], r[i]) for i in range(len(r))), centre(r)))
    near = {i: [] for i in range(len(rows))}
    for i, (b, r, size, edge, c) in enumerate(rows):
        for j in range(i):
            o, q, size2, edge2, c2 = rows[j]
            if b['levels'] != o['levels'] or abs(size - size2) > 0.07 * size or abs(edge - edge2) > 0.06 * edge or math.dist(c, c2) > NEAR:
                continue
            if (len(r) > 4) != (len(q) > 4):
                continue
            mirrored = False
            if fit(r, q)[0] > 1.5:
                mirrored = True
                if fit([(-x, y) for x, y in r], q)[0] > 1.5:
                    continue
            near[i].append((j, mirrored))
            near[j].append((i, mirrored))
    used, out = set(), []
    for i in sorted(near, key=lambda i: (-len(near[i]), i)):
        others = [(j, m) for j, m in near[i] if j not in used]
        if i in used or not others:
            continue
        used |= {i, *[j for j, _m in others]}
        out.append((len(rows[i][1]) > 4, [(rows[i][0], False)] + [(rows[j][0], m) for j, m in sorted(others)]))
    return sorted(out, key=lambda g: (not g[0], -len(g[1])))


def main():
    with open(FOLDER / 'catalog.json', encoding='utf-8') as f:
        found = groups(json.load(f)['buildings'])
    rows = []
    for shaped, group in found:
        first = group[0][0]
        street = next((f'{s} {n[0]}' for b, _m in group for s, n in (b.get('addresses') or {}).items()), '')
        rows.append(dict(shaped=shaped, count=len(group), levels=first['levels'], area=round(first['area']), street=street,
                         modelled=sum(b['status'] == 'modelled' for b, _m in group), osm=[b['osm'] for b, _m in group],
                         mirrored=[b['osm'] for b, m in group if m]))
    for shaped in (True, False):
        some = [r for r in rows if r['shaped'] == shaped]
        print('shaped' if shaped else 'rectangles', len(some), 'groups,', sum(r['count'] for r in some), 'buildings')
    with open(FOLDER / 'twins.json', 'w', encoding='utf-8', newline='\n') as f:
        f.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n]\n')


if __name__ == '__main__':
    main()
