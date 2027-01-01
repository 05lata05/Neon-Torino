"""Plays Neon Torino for about a minute and says whether it works. Started by check_game.bat, which puts this folder in UE_PYTHONPATH;
Unreal runs every init_unreal.py it finds there.

Checks: the level loads with its city and its actors; the car falls on the road, drives and brakes; a walk on foot holds the ground; the
visited places load and nobody falls through them; people, traffic and trams are about; the frame rate; night and day change.
Results: lines "CHECK ok|FAIL <name>: <detail>" in the log, then "CHECK end <failures>". tools/check_game.py reads them.
"""
import traceback

import unreal

LIMIT_FPS = 15
PLACES = (('corso Orbassano', -69, 20), ('corso Sebastopoli', 202, 331), ('via Filadelfia', -118, 453), ('via San Marino', -47, 1042))  # junctions: metres east, south
ACTORS = ('CityTraffic', 'CityPeople', 'CityEvents', 'RoomPeople', 'HomePeople', 'ShopInteriors', 'StreetScene', 'CityWeather', 'CityAudio', 'DeliverySystem', 'Weaponry',
          'TramNetwork')
failures = []


def say(ok, name, detail=''):
    if not ok:
        failures.append(name)
    unreal.log('CHECK {} {}: {}'.format('ok' if ok else 'FAIL', name, detail))


def there(cls, world):
    return [o for o in unreal.ObjectIterator(cls) if 'Default__' not in o.get_name() and o.get_world() == world]


def ground(world, x, y, ignore):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 1500), unreal.Vector(x, y, -500), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False,
                                                 ignore, unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else None


def play():
    pc, waited = None, 0
    while not pc and waited < 90:
        yield 1
        waited += 1
        pc = next((o for o in unreal.ObjectIterator(unreal.PlayerController)
                   if 'Default__' not in o.get_name() and o.get_world() and o.get_controlled_pawn()), None)
    say(bool(pc), 'level', 'the player is in the city after {} s'.format(waited))
    if not pc:
        return
    world, run = pc.get_world(), lambda c: unreal.SystemLibrary.execute_console_command(pc.get_world(), c, pc)
    yield 5
    for name in ACTORS:
        cls = getattr(unreal, name, None)
        n = len(there(cls, world)) if cls else 0
        say(n == 1, name, '{} in the level'.format(n))

    # the car
    car = pc.get_controlled_pawn()
    moves = car.get_components_by_class(unreal.ChaosWheeledVehicleMovementComponent)
    say(bool(moves), 'car', car.get_class().get_name())
    if moves:
        start, up = car.get_actor_location(), car.get_actor_up_vector().z
        say(up > 0.8, 'car stands', 'up {:.2f}'.format(up))
        top = 0.0
        for _ in range(12):
            moves[0].set_brake_input(0.0)
            moves[0].set_throttle_input(1.0)
            yield 0.25
            top = max(top, abs(moves[0].get_forward_speed()) * 0.036)
        far = (car.get_actor_location() - start).length() / 100
        say(far > 3 and top > 10, 'car drives', '{:.0f} m in 3 s, {:.0f} km/h'.format(far, top))
        moves[0].set_throttle_input(0.0)
        for _ in range(12):
            moves[0].set_handbrake_input(True)
            yield 0.25
        end = abs(moves[0].get_forward_speed()) * 0.036
        say(end < max(4, top / 2), 'car brakes', '{:.0f} km/h'.format(end))
        say(car.get_actor_location().z > -300, 'car on the road', 'z {:.0f} cm'.format(car.get_actor_location().z))

    # on foot, by day and by night
    car.set_actor_location(car.get_actor_location() + unreal.Vector(0, 0, 6000), False, True)  # nobody is born inside a car
    before = set(there(unreal.OnFootPlayer, world))
    run('summon /Script/NeonTorino.OnFootPlayer')
    yield 0.5
    me = next((p for p in there(unreal.OnFootPlayer, world) if p not in before and p.root_component), None)
    say(bool(me), 'on foot')
    if not me:
        return
    pc.possess(me)
    weather = there(unreal.CityWeather, world)[0]
    weather.set_day(291)  # a Tuesday of October: school, work, no feast
    for k, (name, east, south) in enumerate(PLACES):
        weather.set_hour(11.0 if k % 2 == 0 else 22.0)
        me.set_actor_location(unreal.Vector(east * 100, south * 100, 3000), False, True)
        z = None
        for _ in range(20):
            yield 0.5
            me.set_actor_location(unreal.Vector(east * 100, south * 100, 3000), False, True)
            z = ground(world, east * 100, south * 100, [me])
            if z is not None:
                break
        say(z is not None, name + ', ground', 'none' if z is None else '{:.0f} cm'.format(z))
        if z is None:
            continue
        me.set_actor_location(unreal.Vector(east * 100, south * 100, z + 120), False, True)
        yield 3
        f0, t0 = unreal.SystemLibrary.get_frame_count(), unreal.SystemLibrary.get_game_time_in_seconds(world)
        for _ in range(20):
            me.add_movement_input(unreal.Vector(1, 0, 0), 1.0, True)
            yield 0.1
        fps = (unreal.SystemLibrary.get_frame_count() - f0) / max(0.01, unreal.SystemLibrary.get_game_time_in_seconds(world) - t0)
        say(40 < me.get_actor_location().z - z < 300, name + ', stands', '{:.0f} cm over it'.format(me.get_actor_location().z - z))
        say(fps > LIMIT_FPS, name + ', frame rate', '{:.0f} per second'.format(fps))


def whole():
    try:
        yield from play()
    except Exception:
        say(False, 'script', traceback.format_exc().replace('\n', ' | '))
    unreal.log('CHECK end {}'.format(len(failures)))
    for o in unreal.ObjectIterator(unreal.PlayerController):
        if o.get_world():
            unreal.SystemLibrary.execute_console_command(o.get_world(), 'quit', o)
            break
    yield 1e9


steps, wait = whole(), 0.0


def tick(seconds):
    global wait
    wait -= seconds
    if wait <= 0:
        wait = next(steps)


unreal.register_slate_post_tick_callback(tick)
