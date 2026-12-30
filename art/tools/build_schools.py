"""The schools of Santa Rita, outside and inside (A7).

    blender --background --python art/tools/build_schools.py -- [school ...] [draft] [none]
    npm run unreal; python tools/street_scene.py --layout          (afterwards: their volumes, trees and lamps in the game)

No names: all of them, with the pictures. `none`: only the files; `draft`: small pictures and no files; `pictures`: no files.
Sources in art/refs/Santa_Rita_Places/STUDY.md. Real: the outlines and storeys (OpenStreetMap); for the thirteen schools that
the city built from a repeated design (functions don_milani, e70, gandhi, industrial, f71, quadrifoglio, bersia, trifoglio) also the bodies,
the heights of the floors, how many classrooms and where, corridors, stairs, gym, offices and the material of the walls, as
drawn and told in the thesis; the exact size of each room is fitted to the outline of that school. The number of storeys of
Antonelli is OSM's (4), not the thesis's (5).
Invented: every inside of the other schools (OUTLINE below), and everywhere windows, doors, colours, furniture, yards, fences,
where the gate is when the map has none. Closed: basements, caretakers' flats (`shut`). Names of rooms and people are not shown.
Each school is two meshes with one pivot: SM_School_<Name> (walls, stairs, roofs, fence: all the collision) and
SM_School_<Name>_Fit (furniture, no collision).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401

import nt_art as nt  # noqa: E402
import places_kit as kit  # noqa: E402
from nt_art import Asset  # noqa: E402
from rooms import CONCRETE, HIGH, House, MIDDLE, NURSERY, PRIMARY, level, room, strip  # noqa: E402

BRICK, CREAM, YELLOW, GREYP, WHITE = 'M_Brick_Turin', 'M_Plaster_Cream', 'M_Plaster_Yellow', 'M_Plaster_Grey', 'M_Plaster_White'
SLATE = 'M_Roof_Flat'
RED, BLUE, GREEN, ORANGE = 'M_Paint_Red', 'M_Paint_Blue', 'M_Paint_Green', 'M_GTT_Yellow'


def don_milani(g1, u1, U, gv0, gv1, l0, l1, V, roof):
    """Classrooms u1..U on 3 floors, offices between, gym 0..g1 (page 136)."""
    a, b = U - 7.5, U - 11.5
    side = (V - 8.4 - 6.8 - (l1 - l0)) / 2
    m = (l0 + l1) / 2

    def floor():
        s0, s1 = l0 - 3.4, l1 + 3.4
        return [strip('v', a, U, 0, V, 'class class class class class class'), room('hall', b, a, 0, V),
                strip('v', u1, b, 0, s0, 'wc=4.2 class'), room('stair', u1, b, s0, l0), room('hall', u1, b, l0, l1), room('stair', u1, b, l1, s1),
                strip('v', u1, b, s1, V, 'class wc=4.2')]
    assert side > 5
    c = u1 - 6.5
    ground = floor() + [room('hall', c, u1, l0, l1), room('hall', g1, c, m - 1.5, m + 1.5), room('office', g1, c, l0, m - 1.5), room('office', g1, c, m + 1.5, l1),
                        room('gym', 0, g1, gv0, gv1 - 9, h=6.8), room('hall', g1 - 3, g1, gv1 - 9, gv1, h=3.4), strip('v', 0, g1 - 3, gv1 - 9, gv1, 'wc wc')]
    if gv0 < m - 1.5 and m + 1.5 > gv1 - 9:
        raise AssertionError('the passage misses the gym')
    first = floor() + [room('hall', g1, u1, m - 1.5, m + 1.5), strip('u', g1, u1, l0, m - 1.5, 'office office'), strip('u', g1, u1, m + 1.5, l1, 'office office'),
                       room('shut', 0, g1, gv1 - 9, gv1, z=5.5, h=3.4)]
    roofs = [('hip', u1, U, 0, V, 12.9, 3.2, roof), ('hip', g1, u1, l0, l1, 9.3, 2.0, roof), ('hip', 0, g1, gv0, gv1, 8.9, 2.4, roof)]
    return [level(2.1, 3.6, *ground), level(5.7, 3.6, *first), level(9.3, 3.6, *floor())], roofs, [(u1 - 3.2, l0), (u1 - 3.2, l1)]


def e70(parts, z=(0.93, 4.53, 8.13, 11.73, 15.33)):
    """5 floors of 8 rooms and a low gym (page 140). parts: function(storey) -> rooms."""
    return [level(v, 3.6, *parts(i)) for i, v in enumerate(z)]


def casalegno():
    def parts(i):
        front = 'class class class class class class' if i else 'office office hall=14 office office'
        out = [strip('v', 14.5, 21.8, 0, 63.7, front), room('hall', 10.2, 14.5, 0, 63.7), strip('v', 3.6, 10.2, 0, 20.2, 'wc=5 store lab*2 stair=3.4'),
               strip('v', 0, 10.2, 20.2, 44.4, 'lab class library' if i else 'office library office'), strip('v', 4.4, 10.2, 44.4, 63.7, 'stair=3.4 hall=3 wc=5 store')]
        if not i:
            out += [room('hall', -5.2, 4.4, 47.8, 50.8), room('wc', -5.2, 4.4, 50.8, 62.0), room('store', -5.2, 4.4, 44.4, 47.8),
                    room('gym', -26.4, -5.2, 29.5, 68.4, h=6.8)]
        return out
    roofs = [('hip', 3.6, 21.8, 0, 63.7, 18.93, 3.0), ('flat', 0, 3.6, 20.2, 44.4, 18.93), ('flat', -5.2, 4.4, 44.4, 62.0, 4.53), ('gable', -26.4, -5.2, 29.5, 68.4, 7.73, 2.6, SLATE)]
    return e70(parts), roofs, [(21.8, 31.85)]


def cefalonia():
    def parts(i):
        front = 'class class class class class class class' if i else 'office office hall=14 office office'
        out = [strip('u', 0, 66.7, 43.4, 50.5, front), room('hall', 0, 66.7, 39.4, 43.4), strip('u', 46.2, 66.7, 33.2, 39.4, 'stair=3.4 store wc=5'),
               strip('u', 0, 46.2, 27.8, 39.4, 'wc=5 hall=4 stair=3.4 class lab library' if i else 'wc=5 hall=4 stair=3.4 office library office')]
        if not i:
            out += [room('gym', 0, 38.9, 0, 19.6, h=7), strip('u', 0, 38.9, 19.6, 27.8, 'wc=5 hall=4 wc=6 store lab')]
        return out
    roofs = [('hip', 0, 66.7, 33.2, 50.5, 18.93, 3.0), ('flat', 0, 46.2, 27.8, 33.2, 18.93), ('hip', 0, 38.9, 0, 19.6, 7.93, 2.8), ('flat', 0, 38.9, 19.6, 27.8, 4.53)]
    return e70(parts), roofs, [(33.35, 50.5)]


def gandhi():
    """Nine staggered bays, a link with the entrance, offices under the assembly hall, gym (page 156)."""
    w = 63.7 / 9
    m0, m1 = 0.9 + 4 * w, 0.9 + 5 * w

    def bays(i):
        names = ('class class class class', 'class class lab class', 'class library class class', 'class lab class class')[i % 4]
        return [strip('u', 0.9, m0, 0, 6.6, names, 1.5), strip('u', m0, m1, 0.6, 6.6, 'stair=3.5 wc'), strip('u', m1, 64.6, 0, 6.6, names, 1.5),
                room('hall', 0.9, 64.6, 6.6, 9.8), strip('u', 0.9, m0, 9.8, 16.2, names), room('hall', m0, m1, 9.8, 16.2), strip('u', m1, 64.6, 9.8, 16.2, names)]
    ground = bays(0) + [room('steps', m0, m1, 16.2, 21.0, z=0.45, z1=2.25, h=3.3, up_axis='v', up=1), room('hall', m0, m1, 21.0, 28.9, z=0.45, h=3.3),
                        room('hall', m0, 66.5, 28.9, 32.1, z=0.45, h=3.3), strip('u', m0, 66.5, 32.1, 44.8, 'wc=6 stair=3.4 office office office'),
                        room('gym', 0, m0, 28.9, 44.8, z=0.45, h=6.8)]
    for r in ground[-2]:
        r.update(z=0.45, h=3.3)
    first = bays(1) + [dict(r, z=3.75, h=3.6) for r in [room('hall', m0, 66.5, 28.9, 32.1), *strip('u', m0, 66.5, 32.1, 44.8, 'store=6 stair=3.4 stage')]]
    roofs = [('hip', 0.9, 64.6, 0, 16.2, 16.36, 2.6, SLATE), ('gable', m0, m1, 16.2, 28.9, 5.7, 1.2, SLATE), ('hip', m0, 66.5, 28.9, 44.8, 7.35, 2.2, SLATE),
             ('hip', 0, m0, 28.9, 44.8, 7.25, 2.2, SLATE)]
    return [level(2.25, 3.52, *ground), level(5.77, 3.54, *first), level(9.31, 3.52, *bays(2)), level(12.83, 3.52, *bays(3))], roofs, [(m1, 25.0), (m0, 25.0)]


def industrial(length, gym, back, turn):
    """Prefabricated: 3 floors of 8 classrooms on a middle corridor, stairs, second body with hall and gym (page 160)."""
    L = length

    def body():
        return [strip('v', 1.4, 8.8, 0, L, 'wc=5 class class class class'), room('hall', 8.8, 13.3, 0, L), strip('v', 13.3, 20.7, 0, L, 'wc=5 class class class class'),
                room('hall', 6.0, 14.9, L, L + 1.6), room('stair', 6.0, 9.6, L + 1.6, L + 6.8)]
    s = L + 6.8
    E = s + 10.4
    lo, hi = gym
    ground = body() + [room('steps', 9.6, 14.9, L + 1.6, s, z=0.2, z1=1.6, h=3.1, up_axis='v', up=1)] + [
        dict(r, z=0.2, h=3.1) for r in [room('hall', 6.0, 18.0, s, E), *strip('v', *back, s, E, 'wc office')]] + [room('gym', lo, hi, s, E, z=0.2, h=6.2)]
    first = body() + [room('steps', 9.6, 14.9, L + 1.6, s, z=3.3, z1=4.7, h=3.1, up_axis='v', up=1)] + [
        dict(r, z=3.3, h=3.1) for r in [room('hall', 6.0, 18.0, s, s + 3), *strip('u', 6.0, 18.0, s + 3, E, 'office lab'), *strip('v', *back, s, E, 'office lab')]]
    levels = [level(1.6, 3.1, *ground), level(4.7, 3.1, *first), level(7.8, 3.1, *body())]
    roofs = [('gable', 1.4, 20.7, 0, L, 10.9, 1.4, SLATE, 'v'), ('flat', 6.0, 14.9, L, s, 10.9), ('gable', min(lo, back[0]), max(hi, back[1]), s, E, 6.4, 1.5, SLATE, 'u')]
    entries = [(12.0, E)]
    if turn:  # the branch of the Cavour: the same building with the classrooms on the other side
        du, dv = turn
        for lv in levels:
            for r in lv:
                u0, u1, v0, v1 = r['r']
                r['r'] = (u0 + du, u1 + du, dv - v1, dv - v0)
                if 'up' in r:
                    r['up'] = -r['up']
        roofs = [(k, u0 + du, u1 + du, dv - v1, dv - v0, *rest) for k, u0, u1, v0, v1, *rest in roofs]
        entries = [(u + du, dv - v) for u, v in entries]
    return levels, roofs, entries


def f71():
    """Three nuclei of two sections round a hall (page 148)."""
    ground = [room('hall', 20.7, 40.1, 20.9, 30.0), room('hall', 20.7, 32.6, 30.0, 36.3), strip('v', 32.6, 40.1, 30.0, 39.5, 'office wc=3.6'),
              strip('u', 0, 20.7, 20.9, 26.6, 'play play'), room('hall', 0, 20.7, 26.6, 29.8), strip('u', 0, 20.7, 29.8, 36.3, 'play wc=4 play'),
              strip('v', 20.7, 27.6, 0, 20.9, 'play play'), room('hall', 27.6, 31, 0, 20.9), strip('v', 31, 39.5, 0, 20.9, 'play wc=4 play'),
              strip('u', 40.1, 57.4, 18.6, 23.0, 'play play'), room('hall', 40.1, 57.4, 23.0, 26.0), strip('u', 40.1, 57.4, 26.0, 30.7, 'play wc=4 play')]
    levels = [level(0.8, 3.4, *ground), level(4.2, 3.0, room('shut', 27.6, 39.5, 0, 9))]
    roofs = [('flat', 20.7, 40.1, 20.9, 36.3, 4.2), ('flat', 32.6, 40.1, 36.3, 39.5, 4.2), ('flat', 0, 20.7, 20.9, 36.3, 4.2), ('flat', 20.7, 39.5, 0, 20.9, 4.2),
             ('flat', 40.1, 57.4, 18.6, 30.7, 4.2), ('flat', 27.6, 39.5, 0, 9, 7.2)]
    return levels, roofs, [(26.6, 36.3)]


def quadrifoglio(A, B, C, D, kitchen, roof, entries):
    """Four square blocks round a hall with four glazed arms: two sections in each of three, kitchen and offices in one (page 182)."""
    def block(r, serve):
        u0, u1, v0, v1 = r
        h = (v1 - v0 - 4.4) / 2
        a, b = v0 + h, v0 + h + 4.4
        if serve:
            return [strip('u', u0, u1, v0, a, 'kitchen store=4'), room('hall', u0, u1, a, b), strip('u', u0, u1, b, v1, 'office office wc=4')]
        return [strip('u', u0, u1, v0, a, 'play play'), room('hall', u0, u1, a, b), strip('u', u0, u1, b, v1, 'play wc=4 play')]
    halls = [room('hall', A[1], B[0], max(A[2], B[2]), A[3]), room('hall', D[1], B[0], A[3], C[2]), room('hall', A[0], D[1], A[3], D[2]),
             room('hall', B[0], C[1], B[3], C[2]), room('hall', D[1], C[0], C[2], min(C[3], D[3]))]
    levels = [level(1.1, 3.3, *halls, *(block(r, i == kitchen) for i, r in enumerate((A, B, C, D))))]
    roofs = [('hip', *r, 4.4, 3.4, roof) for r in (A, B, C, D)] + [('flat', *h['r'], 4.4) for h in halls]
    n, s = halls[0]['r'], halls[4]['r']
    return levels, roofs, [((n[0] + n[1]) / 2, n[2]) if e == 'n' else ((s[0] + s[1]) / 2, s[3]) for e in entries]


def bersia(left, body, mid, right, mv0, roof):
    """A long body with three arms, all on one floor (page 128). left, right: (v0, v1) of the end arms."""
    u0, u1, v0, v1, U = body
    m0, m1 = mid
    c = v1 - 3.0
    parts = [room('hall', u0, u1, c, v1), strip('u', u0, m0, v0, c, 'wc' if m0 - u0 < 8 else 'wc office'), room('canteen', m0, m1, mv0 + 7.5, c),
             strip('u', m0, m1, mv0, mv0 + 7.5, 'kitchen store=4'), strip('u', m1, u1, v0, c, 'wc office'),
             strip('u', 0, u0, left[0], c, 'play play'), room('hall', 0, u0, c, v1), strip('u', 0, u0, v1, left[1], 'play play'),
             room('play', u1, U, right[0], v1), room('play', u1, U, v1, right[1])]
    roofs = [('hip', u0 - 2, u1 + 2, v0, v1, 3.9, 1.7, roof), ('hip', m0, m1, mv0, v0 + 3, 3.9, 1.9, roof), ('hip', 0, u0, left[0], left[1], 3.9, 2.1, roof),
             ('hip', u1, U, right[0], right[1], 3.9, 1.8, roof)]
    return [level(0.6, 3.3, *parts)], roofs, [((m1 + u1) / 2, v1)]


def trifoglio():
    """Three nuclei on one floor round a block of two (page 188)."""
    ground = [strip('u', 0, 19.1, 2.8, 9.6, 'play play'), room('hall', 0, 19.1, 9.6, 13.0), strip('u', 0, 19.1, 13.0, 22.1, 'play wc=5 play'),
              room('hall', 19.1, 30.5, 5.4, 17.0), room('canteen', 30.5, 45.9, 0, 17.0),
              room('hall', 20.2, 24.2, 17.0, 33.3), strip('v', 24.2, 35.7, 17.0, 33.3, 'play wc=4 play')]
    levels = [level(1.3, 3.3, *ground), level(4.6, 3.1, room('shut', 19.1, 30.5, 5.4, 17.0))]
    roofs = [('hip', 0, 19.1, 2.8, 22.1, 4.6, 3.0, SLATE), ('hip', 19.1, 30.5, 5.4, 17.0, 7.7, 2.2, SLATE), ('hip', 30.5, 45.9, 0, 17.0, 4.6, 2.8, SLATE),
             ('hip', 20.2, 35.7, 17.0, 33.3, 4.6, 2.8, SLATE)]
    return levels, roofs, [(24.8, 5.4)]


# ---- the others: outline and storeys of the map, inside invented ----

def ada_negri():
    def floor(i):
        c = 'class class class' if i else 'office class class'
        out = [strip('v', 30.7, 36.9, 24.3, 53.3, 'class class class wc=5'), room('hall', 36.9, 40.3, 12.2, 53.3), strip('v', 40.3, 46.7, 12.2, 53.3, 'stair=3.6 lab hall=5.8 class class class wc=5'),
               room('hall', 46.7, 51.1, 18.9, 24.7), strip('v', 51.1, 58.4, 0, 31.7, 'wc=5 class class hall=5.8 class'), room('hall', 58.4, 62.0, 0, 31.7),
               strip('v', 62.0, 69.5, 0, 31.7, 'stair=3.6 class class hall=3.4 lab'), strip('u', 69.5, 91.2, 19.8, 24.9, 'office wc=5 office'), None, None]
        # the strips with a passage are cut so that the passage falls on the corridors
        out[2] = [room('stair', 40.3, 46.7, 12.2, 15.6), room('store', 40.3, 46.7, 15.6, 18.9), room('hall', 40.3, 46.7, 18.9, 24.7), *strip('v', 40.3, 46.7, 24.7, 53.3, 'class class lab wc=5')]
        out[4] = [*strip('v', 51.1, 58.4, 0, 18.9, 'wc=4 class class'), room('hall', 51.1, 58.4, 18.9, 24.7), room('class', 51.1, 58.4, 24.7, 31.7)]
        out[6] = [*strip('v', 62.0, 69.5, 0, 19.8, 'stair=3.6 class class'), room('store', 62.0, 69.5, 19.8, 24.9), room('hall', 62.0, 69.5, 24.9, 28.1), room('store', 62.0, 69.5, 28.1, 31.7)]
        out[8] = [room('hall', 69.5, 91.2, 24.9, 28.1), *strip('u', 69.5, 91.2, 28.1, 31.7, 'store wc store')]
        out[9] = [room('hall', 91.2, 94.6, 15.8, 47.3), *strip('v', 94.6, 103.3, 15.8, 47.3, 'stair=3.6 class class class ' + ('library' if i else 'office'))]
        del c
        if not i:
            out += [room('gym', 0, 30.7, 9.3, 24.3, h=6.8), strip('u', 20.3, 30.7, 24.3, 34.9, 'wc wc')]
            out += [room('canteen', 30.7, 36.9, 12.2, 24.3)]
        else:
            out += [room('library', 30.7, 36.9, 12.2, 24.3)]
        return [x for x in out if x]
    roofs = [('hip', 0, 30.7, 9.3, 24.3, 7.7, 2.2, 'M_Metal_Grey'), ('flat', 20.3, 30.7, 24.3, 34.9, 4.5), ('hip', 30.7, 46.7, 12.2, 53.3, 11.7, 2.4, 'M_Metal_Grey'), ('flat', 46.7, 51.1, 18.9, 24.7, 11.7),
             ('hip', 51.1, 69.5, 0, 31.7, 11.7, 2.4, 'M_Metal_Grey'), ('gable', 69.5, 91.2, 19.8, 31.7, 11.7, 1.8, 'M_Metal_Grey'), ('hip', 91.2, 103.3, 15.8, 47.3, 11.7, 2.0, 'M_Metal_Grey')]
    return [level(0.9 + 3.6 * i, 3.6, *floor(i)) for i in range(3)], roofs, [(38.6, 53.3), (60.2, 31.7), (38.6, 12.2)]


def mazzini():
    def floor(i):
        back = [*strip('v', 31.4, 39.6, 10.6, 55.4, 'stair=3.6 class wc=5 lab class ' + ('library' if i else 'office')), room('hall', 31.4, 39.6, 55.4, 58.6), *strip('v', 31.4, 39.6, 58.6, 74.0, 'stair=3.6 wc=4 class')]
        out = [strip('v', 43.2, 50.5, 10.6, 64.0, 'class class class ' + ('class' if i else 'hall') + ' class class class'), room('hall', 39.6, 43.2, 10.6, 74.0), back,
               strip('v', 43.2, 50.5, 64.0, 74.0, 'office'), room('hall', 0, 31.4, 55.4, 58.6), strip('u', 0, 29.3, 50.7, 55.4, 'office wc=5 store office'), strip('u', 0, 29.3, 58.6, 63.4, 'office lab office')]
        if not i:
            out += [room('gym', 31.4, 50.5, 0.3, 10.6, h=5.6)]
        return out if i < 2 else out[:4]
    roofs = [('hip', 31.4, 50.5, 10.6, 74.0, 12.0, 3.4), ('hip', 0, 31.4, 50.7, 63.4, 8.4, 2.2), ('flat', 31.4, 50.5, 0.3, 10.6, 6.7)]
    v = 10.6 + 53.4 / 7 * 3.5
    return [level(1.0 + 3.7 * i, 3.7, *floor(i)) for i in range(3)], roofs, [(50.5, v)]


def sinigaglia():
    def floor(i):
        core = ('stair=3.6 wc=5 library lab hall=6 lab store=4 wc=5 stair=3.6' if i else 'stair=3.6 wc=5 canteen office hall=6 office kitchen=5 wc=5 stair=3.6')
        side = 'class class class class class class class'
        # the corner u < 8.9, v > 55.2 is the wall of the Piscina Sebastopoli next door
        out = [strip('v', 0, 7.6, 0, 55.2, side), room('hall', 7.6, 11.4, 0, 55.2), room('hall', 8.9, 11.4, 55.2, 57.5), strip('v', 11.4, 25.5, 0, 57.5, core), room('hall', 25.5, 29.3, 0, 57.5),
               strip('v', 29.3, 36.9, 0, 57.5, side if i else 'class class class hall=7 class class class')]
        if not i:
            out += [strip('u', 8.9, 28.1, 57.5, 63.0, 'hall=2.5 wc wc'), room('gym', 8.9, 28.1, 63.0, 82.4, h=7)]
        return out
    roofs = [('flat', 0, 36.9, 0, 55.2, 11.4), ('flat', 8.9, 36.9, 55.2, 57.5, 11.4), ('flat', 8.9, 28.1, 57.5, 63.0, 4.2), ('flat', 8.9, 28.1, 63.0, 82.4, 7.6)]
    return [level(0.6 + 3.6 * i, 3.6, *floor(i)) for i in range(3)], roofs, [(36.9, 28.75)]


def lindgren():
    parts = [room('hall', 0, 70.2, 11.5, 14.7), room('play', 0, 11.1, 0, 11.5), room('office', 11.1, 18.6, 5.9, 11.5), room('play', 18.6, 29.6, 0, 11.5), room('wc', 29.6, 40.2, 7.7, 11.5),
             room('play', 40.2, 52.1, 0.6, 11.5), room('office', 52.1, 59.3, 7.6, 11.5), room('play', 59.3, 70.2, 0.4, 11.5), room('store', 0, 4.9, 14.7, 20.7), room('canteen', 4.9, 17.0, 14.7, 33.4),
             room('kitchen', 17.0, 23.6, 14.7, 33.4), room('wc', 23.6, 29.8, 14.7, 29.2), room('hall', 29.8, 40.2, 14.7, 24.5), room('play', 40.2, 46.4, 14.7, 26.0),
             strip('u', 46.4, 64.1, 14.7, 33.0, 'play play'), room('store', 64.1, 70.2, 14.7, 18.2)]
    roofs = [('flat', *r['r'], 3.9) for p in parts for r in (p if isinstance(p, list) else [p])]
    return [level(0.5, 3.4, *parts)], roofs, [(35.0, 24.5)]


def colombatto():
    def tower(i):
        w = 'class class stair=3.6 lab class ' + ('class wc=5' if i else 'office wc=5')
        out = [strip('v', 48.3, 56.6, 20.7, 74.8, w), room('hall', 56.6, 60.2, 20.7, 74.8),
               strip('v', 60.2, 67.8, 20.7, 74.8, ('wc=5 class class stair=3.6 class class' if i else 'office hall=8 class stair=3.6 class class'))]
        return out
    low = [room('hall', 8.0, 48.3, 12.6, 16.2), room('hall', 48.3, 56.6, 12.6, 20.7), room('hall', 56.6, 60.2, 12.6, 20.7), strip('u', 8.0, 60.2, 0.5, 12.6, 'library lab canteen*1.5 kitchen=8 lab'),
           room('hall', 18.0, 21.6, 16.2, 57.0), strip('v', 8.0, 18.0, 16.2, 57.0, 'lab lab wc=5 lab lab'), strip('u', 21.6, 40.0, 44.1, 57.0, 'kitchen canteen'),
           room('hall', -6.2, 8.0, 12.6, 16.2), room('gym', -12.4, 37.2, -30.0, -2.0, h=7), room('hall', -6.2, -2.6, -2.0, 12.6), strip('v', -2.6, 8.0, -2.0, 12.6, 'wc wc'), room('store', -6.2, 8.0, 16.2, 28.7),
           strip('u', -12.4, 37.2, -38.8, -30.0, 'wc store stage*2'),
           room('hall', 56.6, 60.2, 74.8, 80.0), strip('u', 24.1, 84.4, 80.0, 84.0, 'store hall*9 store'), room('stage', 24.1, 52.0, 84.0, 106.0, h=5), strip('u', 52.0, 84.4, 84.0, 106.0, 'canteen lab')]
    levels = [level(0.6, 3.5, *tower(0), *low)] + [level(0.6 + 3.5 * i, 3.5, *tower(i)) for i in range(1, 5)]
    red = 'M_RoofTiles_Coppi'
    roofs = [('hip', 48.3, 67.8, 20.7, 74.8, 18.1, 3.0), ('hip', 8.0, 60.2, 0.5, 16.2, 4.1, 2.4), ('flat', 48.3, 60.2, 16.2, 20.7, 4.1), ('gable', 8.0, 21.6, 16.2, 57.0, 4.1, 2.0),
             ('gable', 21.6, 40.0, 44.1, 57.0, 4.1, 1.8), ('hip', -12.4, 37.2, -30.0, -2.0, 7.6, 3.0), ('flat', -12.4, 37.2, -38.8, -30.0, 4.1), ('hip', -6.2, 8.0, -2.0, 28.7, 4.1, 1.8),
             ('flat', 56.6, 60.2, 74.8, 80.0, 4.1), ('flat', 24.1, 84.4, 80.0, 84.0, 4.1), ('hip', 24.1, 52.0, 84.0, 106.0, 5.6, 2.6, red), ('hip', 52.0, 84.4, 84.0, 106.0, 4.1, 2.6, red)]
    v = 20.7 + (54.1 - 8 - 3.6) / 4 + 4
    return levels, roofs, [(67.8, v), (19.8, 57.0)]


def buddies():
    def floor(i):
        a = strip('u', 0, 42.6, 5.8, 15.0, 'class class class stair=3.6 class') + [room('hall', 0, 42.6, 15.0, 18.6)] + strip('u', 0, 42.6, 18.6, 27.0, 'class library wc=5 lab ' + ('stage' if i else 'office')) + \
            [room('hall', 0, 42.6, 27.0, 30.4)] + [room('hall', 42.6, 48.0, 15.0, 30.4)]
        b = [room('hall', 48.0, 82.9, 15.0, 18.6)] + strip('u', 48.0, 82.9, 5.3, 15.0, 'stair=3.6 class class class') + strip('u', 48.0, 82.9, 18.6, 27.0, 'class wc=5 class class') + [room('hall', 48.0, 82.9, 27.0, 30.4)]
        c = strip('u', 0, 42.6, 30.4, 42.7, 'canteen kitchen=8 lab') if not i else strip('u', 0, 42.6, 30.4, 42.7, 'lab library lab')
        d = [room('gym', 56.0, 82.9, 30.4, 42.5, h=6.5), room('wc', 48.0, 56.0, 30.4, 42.5)] if not i else [room('office', 48.0, 56.0, 30.4, 42.5)]
        return a + b + c + d
    roofs = [('flat', 0, 42.6, 5.8, 42.7, 8.0), ('flat', 48.0, 82.9, 5.3, 30.4, 8.0), ('flat', 48.0, 56.0, 30.4, 42.5, 8.0), ('flat', 56.0, 82.9, 30.4, 42.5, 6.9), ('flat', 42.6, 48.0, 15.0, 30.4, 8.0)]
    return [level(0.4 + 3.8 * i, 3.8, *floor(i)) for i in range(2)], roofs, [(0, 16.8), (82.9, 16.8)]


def consolatrice():
    def floor(i):
        a = [strip('v', 0, 6.8, 5.0, 55.0, 'class class class class class wc=5'), room('hall', 6.8, 10.2, 5.0, 55.0)]
        a += [strip('v', 10.2, 17.0, 14.0, 55.0, 'stair=3.6 class class class lab library')]
        a += [room('hall', 10.2, 77.4, 7.0, 10.2), strip('u', 17.0, 77.4, -4.0, 7.0, 'class class class stair=3.6 class class class wc=5'), room('store', 10.2, 17.0, 5.0, 7.0), room('hall', 10.2, 17.0, 10.2, 14.0)]
        a += [room('hall', 77.4, 81.0, -4.0, 44.0), strip('v', 81.0, 89.2, -4.0, 44.0, 'class class stair=3.6 class class class wc=5')]
        if not i:
            a[2] = strip('v', 10.2, 17.0, 14.0, 55.0, 'stair=3.6 office office kitchen canteen*2')
        return a
    levels = [level(0.7 + 3.8 * i, 3.8, *floor(i)) for i in range(3)]
    levels[0] += level(0.3, 7.5, room('chapel', 60.0, 86.9, 44.0 + 0.4, 58.3))
    roofs = [('hip', 0, 17.0, 5.0, 55.0, 12.1, 3.2), ('hip', 17.0, 77.4, -4.0, 10.2, 12.1, 3.0), ('hip', 77.4, 89.2, -4.0, 44.0, 12.1, 2.8), ('gable', 60.0, 86.9, 44.4, 58.3, 7.8, 4.0, 'M_RoofTiles_Coppi', 'u')]
    return levels, roofs, [(8.5, 55.0), (60.0, 51.35), (79.2, 44.0)]


def domenicane():
    def floor(i):
        out = [strip('u', 0, 36.2, 0, 8.4, 'class class ' + ('class class' if i else 'office hall=5')), room('hall', 0, 36.2, 8.4, 12.4), room('hall', 24.0, 28.0, 12.4, 33.0),
               strip('v', 28.0, 36.2, 12.4, 33.0, 'stair=3.6 class wc=4 class'), strip('v', 12.0, 24.0, 22.4, 40.9, 'canteen kitchen' if not i else 'library lab'), room('hall', 24.0, 26.8, 33.0, 40.9),
               room('play', 36.2, 46.0, 0, 9.0), room('play', 46.0, 55.9, 0, 9.0)]
        return out
    levels = [level(0.6 + 3.6 * i, 3.6, *floor(i)) for i in range(2)]
    roofs = [('gable', 0, 36.2, 0, 12.4, 7.8, 1.6, SLATE), ('hip', 24.0, 36.2, 12.4, 33.0, 7.8, 2.4), ('flat', 12.0, 26.8, 33.0, 40.9, 7.8), ('flat', 12.0, 24.0, 22.4, 33.0, 7.8), ('hip', 36.2, 55.9, 0, 9.0, 7.8, 2.0)]
    return levels, roofs, [(33.7, 0)]


def cottini():
    def floor(i):
        s = 'class class lab stair=3.6 class class class library lab stair=3.6 class class class class' if i else 'lab lab wc=5 stair=3.6 class office hall=8 office class stair=3.6 wc=5 lab lab store=4'
        out = [room('hall', 0, 120.0, 5.2, 8.6), strip('u', 7.3, 112.4, 8.6, 17.8, s), room('office', 0, 7.3, 8.6, 15.3), room('office', 112.4, 120.0, 8.6, 15.3),
               strip('u', 0, 15.1, 0.7, 5.2, 'wc office'), strip('u', 27.7, 38.6, 1.0, 5.2, 'wc store'), strip('u', 80.3, 90.1, 0.8, 5.2, 'wc store')]
        if not i:
            out += [room('hall', 105.8, 120.0, 0, 5.2), room('gym', 105.9, 120.4, -32.8, 0, h=6.2)]
        else:
            out += [room('lab', 105.8, 120.0, 0, 5.2)]
        return out
    roofs = [('hip', 0, 120.0, 5.2, 17.8, 11.7, 3.0), ('flat', 0, 15.1, 0.7, 5.2, 11.7), ('flat', 27.7, 38.6, 1.0, 5.2, 11.7), ('flat', 80.3, 90.1, 0.8, 5.2, 11.7), ('flat', 105.8, 120.0, 0, 5.2, 11.7),
             ('flat', 105.9, 120.4, -32.8, 0, 7.1)]
    k = 7.3 + 5 + 3.6 + (105.1 - 33.2) / 8 * 3 + (105.1 - 33.2) / 8 + 4
    return [level(0.9 + 3.6 * i, 3.6, *floor(i)) for i in range(3)], roofs, [(k, 17.8)]


def agnelli():
    def floor(i):
        front = 'class class class class class class class' if i else 'office class class hall=8 class class office'
        out = [strip('u', 0, 71.6, 0, 7.5, front), room('hall', 0, 71.6, 7.5, 11.0), strip('u', 0, 71.6, 11.0, 20.0, 'stair=3.6 lab wc=6 hall=4 library*1.4 lab wc=6 lab stair=3.6'), room('hall', 0, 71.6, 20.0, 23.5),
               room('store', 0, 8.0, 23.5, 30.1), room('hall', 8.0, 11.5, 23.5, 109.6), strip('u', 11.5, 29.5, 23.5, 30.1, 'lab office'), room('hall', 29.5, 33.0, 23.5, 109.6), room('store', 33.0, 41.4, 23.5, 30.1),
               strip('u', 41.4, 71.6, 23.5, 31.5, 'class class class'), strip('v', 0, 8.0, 30.1, 109.6, 'class class class class wc=5 class class class class'),
               strip('v', 33.0, 41.4, 30.1, 109.6, 'class class class class class class class class wc=5')]
        out += [strip('v', 11.5, 29.5, 30.1, 100.0, 'lab lab library store=5 lab lab')] if i else [strip('v', 11.5, 29.5, 30.1, 70.0, 'canteen*2 kitchen=6 lab'), room('gym', 11.5, 29.5, 70.0, 100.0, h=3.6)]
        return out + [room('store', 11.5, 22.5, 100.0, 109.6), room('stair', 22.5, 29.5, 100.0, 103.6), room('office', 22.5, 29.5, 103.6, 109.6)]
    roofs = [('hip', 0, 71.6, 0, 31.5, 7.8, 3.4), ('hip', 0, 41.4, 31.5, 109.6, 7.8, 3.4)]
    v = (71.6 - 8) / 6 * 3 + 4
    return [level(0.6 + 3.6 * i, 3.6, *floor(i)) for i in range(2)], roofs, [(v, 0)]


def agnelli_liceo():
    def floor(i):
        out = [strip('v', 50.6, 57.6, 6.0, 135.9, 'class class class class class class ' + ('class' if i else 'hall=8') + ' class class class class wc=5 class class class'), room('hall', 47.0, 50.6, 6.0, 135.9),
               strip('v', 40.3, 47.0, 22.0, 54.0, 'stair=3.6 lab wc=5 lab'), strip('v', 40.3, 47.0, 80.0, 135.9, 'stair=3.6 lab wc=5 library lab office stair=3.6'),
               strip('u', 1.0, 47.0, 6.0, 12.0, 'class class class class class'), room('hall', 1.0, 47.0, 12.0, 15.0), strip('u', 1.0, 47.0, 15.0, 22.0, 'class class class class class'),
               room('store', 29.5, 40.3, 77.6 + 2.4, 88.0)]
        return out
    roofs = [('hip', 40.3, 57.6, 6.0, 135.9, 11.4, 3.2), ('hip', 1.0, 47.0, 6.0, 22.0, 11.4, 2.8), ('flat', 29.5, 40.3, 80.0, 88.0, 11.4)]
    k = (129.9 - 13) / 13
    return [level(0.6 + 3.6 * i, 3.6, *floor(i)) for i in range(3)], roofs, [(57.6, 6.0 + k * 6 + 4)]


# name: (building of the map whose axes are used, plan, walls, band, accent, small, more buildings it stands for)
SCHOOLS = {
    'Don_Milani': ('174956556', lambda: don_milani(14.7, 28.4, 46.4, 7.2, 39.1, 15.3, 31.3, 46.2, 'M_Paint_Maroon'), BRICK, CONCRETE, RED, False),
    'Colombatto_Negri': ('243356085', lambda: don_milani(13.9, 29.3, 46.9, 5.2, 35.4, 14.9, 28.5, 43.9, SLATE), BRICK, CONCRETE, BLUE, False),
    'Casalegno': ('106512420', casalegno, BRICK, CONCRETE, GREEN, False),
    'Cefalonia': ('236552227', cefalonia, BRICK, CONCRETE, BLUE, False),
    'Antonelli': ('160591228', gandhi, BRICK, CONCRETE, RED, False),
    'Chiovini': ('230378246', lambda: industrial(36.4, (18.0, 44.6), (0.0, 6.0), None), GREYP, 'M_Paint_White', BLUE, False),
    'Cavour': ('174943519', lambda: industrial(37.0, (-24.3, 6.0), (18.0, 25.2), (24.3, 58.4)), GREYP, 'M_Paint_White', RED, False),
    'Nicholas_Green': ('191434910', f71, CONCRETE, None, ORANGE, True),
    'Munari': ('466886539', lambda: quadrifoglio((5.3, 23.5, 0, 18.9), (28.3, 48.8, 0.6, 20.9), (26.3, 45.3, 26.7, 46.3), (0, 19.6, 23.1, 43.4), 0, 'M_Metal_Grey', 'ns'), BRICK, CONCRETE, ORANGE, True),
    'Violetta_Parra': ('106492142', lambda: quadrifoglio((3.1, 23.6, 0, 21.4), (30.2, 46.3, 7.2, 23.6), (26.5, 45.8, 30.1, 50.3), (0, 20.5, 25.8, 47.1), 1, 'M_Paint_Maroon', 'ns'), BRICK, CONCRETE, GREEN, True),
    'Melo_Fiorito': ('230378247', lambda: bersia((20.0, 38.1), (15.8, 48.3, 20.5, 29.9, 58.0), (21.7, 34.0), (20.5, 37.8), 0.0, 'M_Paint_Maroon'), CREAM, 'M_Paint_White', GREEN, True),
    'Collodi': ('174943522', lambda: collodi_plan(), CREAM, 'M_Paint_White', RED, True),
    'Arborea': ('249735265', trifoglio, BRICK, CONCRETE, BLUE, True),
    'Ada_Negri': ('240469266', ada_negri, BRICK, CONCRETE, GREEN, False),
    'Mazzini': ('190495458', mazzini, YELLOW, 'M_Stone_Light', GREEN, False),
    'Sinigaglia': ('450717249', sinigaglia, GREYP, CONCRETE, BLUE, False),
    'Lindgren': ('243270957', lindgren, CREAM, 'M_Paint_White', ORANGE, True),
    'Colombatto': ('671074561', colombatto, YELLOW, 'M_Paint_White', RED, False),
    'Buddies': ('815671122', buddies, WHITE, 'M_Paint_Blue', BLUE, False),
    'Consolatrice': ('540077594', consolatrice, YELLOW, 'M_Stone_Light', GREEN, False),
    'Domenicane': ('190493211', domenicane, CREAM, 'M_Stone_Light', BLUE, False),
    'Agnelli': ('191127318', agnelli, YELLOW, 'M_Stone_Light', BLUE, False),
    'Agnelli_Liceo': ('191127321', agnelli_liceo, YELLOW, 'M_Stone_Light', RED, False),
    'Cottini': ('243506045', cottini, CREAM, 'M_Stone_Light', RED, False),
}


def build(name):
    """Returns the two meshes, the House, the frame and the instances around it."""
    way, plan, wall, band, accent, small = SCHOOLS[name]
    place = kit.DATA[name.replace('_Liceo', '')]
    ring = next((b[1][:-1] for b in place['buildings'] if b[0] == way), place['outline'][0])
    f = kit.Frame(ring)
    a, fit = Asset('SM_School_' + name, 'Landmarks', 190000), Asset('SM_School_{}_Fit'.format(name), 'Landmarks', 190000, False)
    levels, roofs, entries = plan()
    h = House(a, fit, levels, entries, wall, band, accent, seed=len(name) * 7, small=small,
              dado=('M_Plaster_Ochre', 'M_Paint_Sky', 'M_Paint_Teal', 'M_Plaster_Yellow')[sum(map(ord, name)) % 4])
    for r in roofs:
        h.roof(r[0], *r[1:5], r[5], *(r[6:7] or (0,)), **dict(zip(('mat', 'axis'), r[7:])))
    boxes = [r['box'] for r in h.rooms]

    def solid(p, gap):
        return any(b[0] - gap < p[0] < b[1] + gap and b[2] - gap < p[1] < b[3] + gap for b in boxes) or any(kit.seg_dist(p, *w) < gap for w in ways)
    ways, gates = [], []
    mapped = [f.xy(p) for _i, p, t in place['things'] if t.get('barrier') == 'gate' or t.get('entrance')]
    yard = place['outline'][0] if place['outline'][0] is not ring and name not in ('Collodi', 'Agnelli', 'Agnelli_Liceo') else None  # the last two stand in the open yard of their institute
    if yard:
        yard = [f.xy(p) for p in yard]
        found = []
        for p, _n in h.steps:
            g = kit.way_out(a, yard, p, solid, mapped=mapped)
            if g:
                gates.append(g)
                found.append((p, g))
        gates += [m for m in mapped if kit.edge_dist(m, yard) < 3 and all(math_dist(m, g) > 6 for g in gates)]
        gates = [nearest(g, yard) for g in gates]
        assert found, name + ': no way from the street to a door'
        kit.fences(a, yard, gates, solid)
        ways += found
    more = [[f.xy(p) for p in b[1]] for key in ('buildings', 'areas') for b in place[key] if b[0] != way and (key == 'buildings' or b[2].get('leisure') == 'pitch')]

    def busy(p, gap):
        return solid(p, gap) or any(kit.inside(p, r[:-1]) or kit.edge_dist(p, r[:-1]) < gap for r in more)
    trees, _t = kit.trees(place, f, busy, seed=len(name) * 3, ring=kit.shrink(place['outline'][0])) if name != 'Agnelli_Liceo' else ({}, [])
    return a, fit, h, f, trees, gates


def math_dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def nearest(p, ring):
    best = None
    for a, b in zip(ring, ring[1:] + ring[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        q = (a[0] + t * dx, a[1] + t * dy)
        if best is None or math_dist(p, q) < math_dist(p, best):
            best = q
    return best


def collodi_plan():
    """The Collodi has the plan of the Melo fiorito, fitted to its own outline."""
    levels, roofs, entries = bersia((19.3, 37.2), (16.7, 46.7, 19.3, 29.8, 59.1), (21.2, 33.3), (19.3, 38.0), 0.0, 'M_Paint_Maroon')
    for lv in levels:
        for r in lv:
            u0, u1, v0, v1 = r['r']
            r['r'] = (v0, v1, 59.1 - u1, 59.1 - u0)
    return levels, [(k, v0, v1, 59.1 - u1, 59.1 - u0, *rest) for k, u0, u1, v0, v1, *rest in roofs], [(v, 59.1 - u) for u, v in entries]


# who goes there, from the names of OpenStreetMap; Buddies, Domenicane, Consolatrice: only the primary school of the institute
STAGE = {n: NURSERY for n in ('Nicholas_Green', 'Munari', 'Violetta_Parra', 'Melo_Fiorito', 'Collodi', 'Arborea', 'Lindgren')}
STAGE.update({n: MIDDLE for n in ('Cefalonia', 'Ada_Negri', 'Antonelli')})
STAGE.update({n: HIGH for n in ('Cavour', 'Colombatto', 'Colombatto_Negri', 'Agnelli', 'Agnelli_Liceo', 'Cottini')})
STAGE.update({n: PRIMARY for n in SCHOOLS if n not in STAGE})


def people(name):
    """Arguments of House.instances and House.stands."""
    return dict(stage=STAGE[name], number=1 + list(SCHOOLS).index(name))


MOST_LIT = 26  # lamps of a school that shine from afar


def lamps(h, most=MOST_LIT):
    """For the pictures."""
    rows = sorted(h.lamps, key=lambda r: r[5])[:most]
    return [r[:5] for r in rows]


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    draft, none, only = 'draft' in args, 'none' in args, 'pictures' in args
    names = [a for a in args if a not in ('draft', 'none', 'pictures')] or list(SCHOOLS)
    rows, report, bad = {}, [], []
    for name in names:
        nt.reset()
        try:
            a, fit, h, f, trees, gates = build(name)
        except AssertionError as e:
            bad.append((name, e))
            print('  FAILED', name, e)
            continue
        closed = h.closed_rooms()
        tris = [sum(len(p.verts) - 2 for p in m.bm.faces) for m in (a, fit)]
        count = sum(r['kind'] in ('class', 'lab', 'play') for r in h.rooms)
        print('  {:18s} {:3d} rooms, {:2d} classrooms, closed {} | {} + {} triangles, {} shapes'.format(name, len(h.rooms), count, closed or 'none', *tris, len(a.ucx)))
        if closed:
            bad.append((name, closed))
        lit = lamps(h)
        if not draft and not closed and not only:
            a.export()
            fit.export()
            place = kit.DATA[name.replace('_Liceo', '')]
            points = [mid_inside(b[1][:-1]) for b in place['buildings'] if b[2].get('building') not in ('roof',) and b[0] != '211767603'] or [mid_inside(place['outline'][0])]
            if name.startswith('Agnelli'):  # two models; the third outline of the map is a part of the first building
                points = [mid_inside(b[1][:-1]) for b in place['buildings'] if b[0] == ('191127321' if name == 'Agnelli_Liceo' else '191127318')]
            at, front = [round(v, 2) for v in f.o], [round(v, 4) for v in f.front]
            props = dict(instances=h.instances(f, trees, **people(name)), stands=h.stands(f, **people(name)), lights=kit.lit(f, h.lamps, MOST_LIT), keepClear=[[*f.world(*g), 4.5] for g in gates])
            if name not in ('Collodi', 'Agnelli_Liceo'):
                props.update(instead=kit.shrink(place['outline'][0]), ownTrees=True)
            rows[a.name] = (dict(at=at, front=front, hides='School_' + name.replace('_', ''), replaces=points), props)
            rows[fit.name] = (dict(at=at, front=front), None)
            report += [a, fit]
        a.place()
        fit.place()
        if not draft and not closed and not only:
            nt.save('School_' + name)
        if not none:
            pictures(name, a, fit, h, lit, draft)
    if rows:
        kit.write(rows)
        if len(names) == len(SCHOOLS):
            nt.write_qa('A7_Schools', report)
    assert not bad or draft, bad


def mid_inside(ring):
    """A point well inside an outline."""
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    best = (0, None)
    for i in range(1, 40):
        for j in range(1, 40):
            p = (min(xs) + (max(xs) - min(xs)) * i / 40, min(ys) + (max(ys) - min(ys)) * j / 40)
            if kit.inside(p, ring):
                d = kit.edge_dist(p, ring)
                if d > best[0]:
                    best = (d, p)
    return [round(v, 2) for v in best[1]]


def pictures(name, a, fit, h, lit, draft):
    kit.light_scene(lit)
    size, samples = ((560, 374), 6) if draft else ((1200, 800), 16)
    b = [min(r['box'][0] for r in h.rooms), max(r['box'][1] for r in h.rooms), min(r['box'][2] for r in h.rooms), max(r['box'][3] for r in h.rooms)]
    top = max(r['z'] + r['h'] for r in h.rooms)
    mx, my, w = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, max(b[1] - b[0], b[3] - b[2])
    (px, py), n = h.steps[0]
    side = (-n[1], n[0])
    k = 1 if (mx - px) * side[0] + (my - py) * side[1] < 0 else -1
    nt.camera((mx, my, top * 0.35), (mx + n[0] * w * 0.95 + side[0] * k * w * 0.55, my + n[1] * w * 0.95 + side[1] * k * w * 0.55, top + w * 0.42), 32)
    nt.render(nt.ART / 'renders' / 'A7_School_{}.jpg'.format(name), size, samples)
    for kind, tag in (('class', 'Room'), ('hall', 'Hall')) if not h.small else (('play', 'Room'), ('hall', 'Hall')):
        ok = [r for r in h.rooms if r['kind'] == kind and r['level'] == (1 if tag == 'Room' and len(h.levels) > 1 and not h.small else 0)]
        r = max(ok, key=lambda r: (r['box'][1] - r['box'][0]) * (r['box'][3] - r['box'][2]))
        x0, x1, y0, y1 = r['box']
        extra = bpy.data.lights.new('Room', 'POINT')  # only for the picture: in the game the far rooms have no lamp of their own
        extra.energy, extra.shadow_soft_size = 330, 0.6
        o = bpy.data.objects.new('Room', extra)
        o.location = ((x0 + x1) / 2, (y0 + y1) / 2, r['z'] + r['h'] - 0.8)
        bpy.context.scene.collection.objects.link(o)
        solids = [c for c in a.ucx if isinstance(c, tuple)]
        eyes = [(x, y, r['z'] + 1.9) for x, y in ((x0 + 0.8, y0 + 0.8), (x1 - 0.8, y0 + 0.8), (x0 + 0.8, y1 - 0.8), (x1 - 0.8, y1 - 0.8), ((x0 + x1) / 2, y0 + 0.8))]
        eye = next((e for e in eyes if not any(all(abs(e[k] - at[k]) < s[k] / 2 + 0.12 for k in range(3)) for s, at in solids)
                    and not any(math_dist(e, (r['box'][int(d[0][1])], d[1]) if d[0][0] == 'x' else (d[1], r['box'][2 + int(d[0][1])])) < 1.6 for d in r['doors'])), eyes[0])
        nt.camera(((x0 + x1) / 2, (y0 + y1) / 2, r['z'] + 1.1), eye, 17)
        nt.render(nt.ART / 'renders' / 'A7_School_{}_{}.jpg'.format(name, tag), size, samples)


if __name__ == '__main__':
    main()
