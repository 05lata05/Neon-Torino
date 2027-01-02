"""Unreal Editor script: rebuilds the Santa Rita city in the SantaRita level in one go.

1. opens the level /Game/Maps/SantaRita;
2. imports unreal/import/santa_rita.glb into /Game/SantaRita, only the meshes that are new or changed (the hash of each mesh is in
   the metadata of its asset): time and Git LFS objects follow what changed, not the size of the city;
3. gives every city mesh collision that follows its real shape ("use complex as simple") and puts the procedural
   facade materials of facade_materials.py (windows per floor and bay) on its Facade_* slots;
4. keeps one Static Mesh Actor per mesh at the origin in the outliner folder "SantaRita" (the glTF vertices are
   already in world space): existing actors are reused by label, missing ones added, stale ones removed;
5. sets the GameMode Override to the vehicle game mode and puts one Player Start at 0, 0, 100;
6. saves the level, its actors and the imported assets.

Run it in the Unreal Editor (Tools > Execute Python Script... > this file) after `npm run unreal` has regenerated
the .glb. Needs the "Python Editor Script Plugin" and "Editor Scripting Utilities" (already enabled in
NeonTorino.uproject). It can be run again at any time: it updates the city, it does not duplicate it, and when
a mesh has not changed it changes no file (so Git sees nothing to commit).
The level itself (lights, sky, fog) must already exist: the script does not create it.

Tried in Unreal Engine 5.8 (headless and Tools > Execute Python Script).
"""
import hashlib
import importlib
import json
import os
import struct
import sys

import unreal

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.append(SCRIPT_DIR)
import facade_materials  # noqa: E402 (needs SCRIPT_DIR on the path)

importlib.reload(facade_materials)  # the editor keeps modules between runs: pick up changes to the file
GLB = os.path.normpath(os.path.join(SCRIPT_DIR, '..', 'import', 'santa_rita.glb'))
LEVEL = '/Game/Maps/SantaRita'
DEST = '/Game/SantaRita'  # imported meshes and materials
FOLDER = 'SantaRita'  # outliner folder of the city actors
GAME_MODE = '/Game/VehicleTemplate/Blueprints/BP_VehicleAdvGameMode'
PLAYER_START = unreal.Vector(0, 0, 100)  # centimetres: on the street next to piazza Santa Rita
# metadata tag on every city mesh: its hash (mesh_hashes). Until January 2027 it was the SHA-1 of the whole .glb: the meshes that
# still have that one are looked up in LEGACY, {SHA-1: {mesh: hash}}, so that they are not written again for a tag.
GLB_TAG = 'NeonTorinoGlbSha1'
LEGACY = os.path.normpath(os.path.join(SCRIPT_DIR, '..', 'import', 'legacy_hashes.json'))


def read_glb(path):
    with open(path, 'rb') as f:
        data = f.read()
    size = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + size].decode('utf-8')), data[28 + size:]


def mesh_hashes(gltf, binary):
    """{mesh: hash of its vertices, triangles and materials}; the same rule as tools/city_diff.py."""
    out = {}
    for mesh in gltf['meshes']:
        h = hashlib.sha1()
        for part in mesh['primitives']:
            h.update(gltf['materials'][part['material']]['name'].encode())
            for accessor in list(part['attributes'].values()) + [part['indices']]:
                view = gltf['bufferViews'][gltf['accessors'][accessor]['bufferView']]
                h.update(binary[view['byteOffset']:view['byteOffset'] + view['byteLength']])
        out[mesh['name']] = h.hexdigest()[:16]
    return out


def never_alone(gltf, names):
    """These meshes, with the smallest other one if there is a single one: the importer names a lone mesh after the file."""
    if len(names) != 1 or len(gltf['meshes']) < 2:
        return set(names)
    others = [m for m in gltf['meshes'] if m['name'] not in names]
    return set(names) | {min(others, key=lambda m: sum(gltf['accessors'][p['indices']]['count'] for p in m['primitives']))['name']}


def write_part(gltf, binary, names, path):
    """A .glb with only these meshes. Same file name as the whole city: the importer makes the folder of the assets from it."""
    views, accessors, meshes, chunks, at = [], [], [], [], 0
    for mesh in gltf['meshes']:
        if mesh['name'] not in names:
            continue
        parts = []
        for part in mesh['primitives']:
            new = {}
            for key, old in list(part['attributes'].items()) + [('indices', part['indices'])]:
                accessor = dict(gltf['accessors'][old])
                view = dict(gltf['bufferViews'][accessor['bufferView']])
                chunk = binary[view['byteOffset']:view['byteOffset'] + view['byteLength']]
                chunk += b'\0' * (-len(chunk) % 4)
                view['byteOffset'] = at
                at += len(chunk)
                chunks.append(chunk)
                accessor['bufferView'] = len(views)
                views.append(view)
                new[key] = len(accessors)
                accessors.append(accessor)
            indices = new.pop('indices')
            parts.append({'attributes': new, 'indices': indices, 'material': part['material']})
        meshes.append({'name': mesh['name'], 'primitives': parts})
    # only the materials in use, or the importer writes them all again
    used = sorted({p['material'] for m in meshes for p in m['primitives']})
    for m in meshes:
        for p in m['primitives']:
            p['material'] = used.index(p['material'])
    nodes = {gltf['meshes'][n['mesh']]['name']: n for n in gltf['nodes'] if 'mesh' in n}
    part = dict(gltf, meshes=meshes, accessors=accessors, bufferViews=views, buffers=[{'byteLength': at}], materials=[gltf['materials'][i] for i in used],
                nodes=[dict(nodes[m['name']], mesh=i) for i, m in enumerate(meshes)],
                scenes=[dict(gltf['scenes'][0], nodes=list(range(len(meshes))))])
    text = json.dumps(part).encode('utf-8')
    text += b' ' * (-len(text) % 4)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + at) + struct.pack('<II', len(text), 0x4E4F534A) + text)
        f.write(struct.pack('<II', at, 0x004E4942) + b''.join(chunks))


def matches(asset_name, mesh_name):
    """The importer may add a prefix ("SM_") and replace characters such as '-' in negative tile numbers."""
    for n in (mesh_name, mesh_name.replace('-', '_')):
        if asset_name == n or asset_name.endswith('_' + n):
            return True
    return False


def import_city(path):
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', path)
    task.set_editor_property('destination_path', DEST)
    task.set_editor_property('automated', True)  # no import dialog: default options
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('save', True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return {str(p).split('.')[-1] for p in task.get_editor_property('imported_object_paths') or []}


def city_meshes(names):
    """The imported static meshes, in the order of the .glb, and the names of the meshes not found."""
    assets = {}
    for path in unreal.EditorAssetLibrary.list_assets(DEST, recursive=True, include_folder=False):
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.StaticMesh):
            assets[asset.get_name()] = asset
    found, missing = [], []
    for name in names:
        hit = [a for n, a in assets.items() if matches(n, name)]
        # the exact name wins over a prefixed one, so "Ground" never picks up an unrelated mesh
        hit.sort(key=lambda a: len(a.get_name()))
        if hit:
            found.append(hit[0])
        else:
            missing.append(name)
    return found, missing


def imported_hash(mesh, name, legacy):
    tag = str(unreal.EditorAssetLibrary.get_metadata_tag(mesh, GLB_TAG))
    return legacy[tag].get(name) if tag in legacy else tag


def set_collision(meshes, tags, facades):
    """Collision "use complex as simple", the tags {asset name: hash} and the facade materials ({slot name: material}); a mesh is
    saved only when one of them changes."""
    lib = unreal.EditorAssetLibrary
    complex_as_simple = unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    done, skipped = 0, []
    for mesh in meshes:
        dirty = False
        for index, slot in enumerate(mesh.static_materials):
            wanted = facades.get(str(slot.material_slot_name))
            if wanted is not None and slot.material_interface != wanted:
                mesh.set_material(index, wanted)
                dirty = True
        if mesh.get_name() in tags:
            lib.set_metadata_tag(mesh, GLB_TAG, tags[mesh.get_name()])
            dirty = True
        body = mesh.get_editor_property('body_setup')
        if body is None:
            skipped.append(mesh.get_name())
        else:
            # the mesh itself is the collision: exact for roads and buildings, fine for static scenery
            if body.get_editor_property('collision_trace_flag') != complex_as_simple:
                body.set_editor_property('collision_trace_flag', complex_as_simple)
                dirty = True
            done += 1
        if dirty:
            lib.save_loaded_asset(mesh, False)
    if skipped:
        unreal.log_warning('No body setup (set Collision Complexity by hand): ' + ', '.join(skipped))
    return done


def load_city_actors(names):
    """World Partition keeps in memory only the actors near the camera (none when the editor has just opened the
    level), so get_all_level_actors() misses the city: load every city actor before replacing it. That includes the
    actors of meshes that an older .glb had: their assets are still in DEST, and place_city() must see them to remove them."""
    lib = unreal.WorldPartitionBlueprintLibrary
    paths = unreal.EditorAssetLibrary.list_assets(DEST, recursive=True, include_folder=False)
    names = set(names) | {str(path).split('.')[-1] for path in paths}
    mesh_actor = unreal.StaticMeshActor.static_class()
    guids = [d.guid for d in lib.get_actor_descs()
             if d.native_class == mesh_actor and any(matches(str(d.label), n) for n in names)]
    if guids:
        lib.load_actors(guids)
    return len(guids)


def place_city(actors, meshes):
    """One Static Mesh Actor per mesh. An existing actor with the same label is reused, so that running the script
    again does not rewrite every one-file-per-actor package (and Git LFS object) when the city has not changed.
    Returns (reused, created, removed)."""
    old = {}
    extra = []
    for a in actors.get_all_level_actors():
        if str(a.get_folder_path()) != FOLDER:
            continue
        label = a.get_actor_label()
        if label in old or not isinstance(a, unreal.StaticMeshActor):
            extra.append(a)  # duplicates and anything else left in the folder
        else:
            old[label] = a
    reused = created = 0
    for mesh in meshes:
        actor = old.pop(mesh.get_name(), None)
        if actor is None:
            actor = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
            actor.set_actor_label(mesh.get_name())
            actor.set_folder_path(FOLDER)
            created += 1
        else:
            reused += 1
        component = actor.static_mesh_component
        if component.static_mesh != mesh:
            component.set_static_mesh(mesh)
        if mesh.get_name() == 'Ground' and actor.get_editor_property('is_spatially_loaded') is not False:
            actor.modify()  # one mesh under the whole map: World Partition must not unload it far from its middle
            actor.set_editor_property('is_spatially_loaded', False)
        if actor.get_actor_location() != unreal.Vector(0, 0, 0):
            actor.set_actor_location(unreal.Vector(0, 0, 0), False, False)
    stale = list(old.values()) + extra  # meshes no longer in the .glb, duplicates
    for actor in stale:
        actors.destroy_actor(actor)
    return reused, created, len(stale)


def set_game_mode(world):
    game_mode = unreal.EditorAssetLibrary.load_blueprint_class(GAME_MODE)
    if game_mode is None:
        unreal.log_warning('Game mode not found: ' + GAME_MODE + ' (set World Settings > GameMode Override by hand)')
        return
    world.get_world_settings().set_editor_property('default_game_mode', game_mode)


def set_player_start(actors):
    starts = [a for a in actors.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    for extra in starts[1:]:
        actors.destroy_actor(extra)
    start = starts[0] if starts else actors.spawn_actor_from_class(unreal.PlayerStart, PLAYER_START)
    start.set_actor_location(PLAYER_START, False, False)
    start.set_actor_rotation(unreal.Rotator(0, 0, 0), False)


def main():
    if not os.path.isfile(GLB):
        raise RuntimeError('Missing {}: run `npm run unreal` first'.format(GLB))
    if not unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        raise RuntimeError('Missing level {}: create it first (unreal/README.md, "How the level was built")'.format(LEVEL))

    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world_of = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    if not level_editor.load_level(LEVEL):
        raise RuntimeError('Could not open ' + LEVEL)

    gltf, binary = read_glb(GLB)
    names = [n['name'] for n in gltf['nodes'] if 'mesh' in n]
    hashes = mesh_hashes(gltf, binary)
    with open(LEGACY, encoding='utf-8') as f:
        legacy = json.load(f)
    meshes, missing = city_meshes(names)
    there = [n for n in names if n not in set(missing)]
    imported = set(missing) | {n for n, m in zip(there, meshes) if imported_hash(m, n, legacy) != hashes[n]}
    tags = {}
    if imported:
        imported = never_alone(gltf, imported)
        part = os.path.join(SCRIPT_DIR, '..', 'NeonTorino', 'Saved', 'CityImport', os.path.basename(GLB))
        part = os.path.normpath(part)
        write_part(gltf, binary, imported, part)
        done = import_city(part)
        meshes, missing = city_meshes(names)
        there = [n for n in names if n not in set(missing)]
        tags = {m.get_name(): hashes[n] for n, m in zip(there, meshes) if n in imported and m.get_name() in done}
        if len(tags) < len(imported):  # without the new tag they are tried again next time
            unreal.log_warning('Santa Rita: {} of {} changed meshes not imported, see the Output Log'.format(len(imported) - len(tags), len(imported)))
    if missing:
        unreal.log_warning('Santa Rita: {} meshes of the .glb not found under {}: {}'.format(
            len(missing), DEST, ', '.join(missing[:20])))
    if not meshes:
        raise RuntimeError('No Santa Rita meshes imported under ' + DEST + ': check the Output Log')
    collided = set_collision(meshes, tags, facade_materials.ensure())
    load_city_actors(names)
    reused, created, removed = place_city(actors, meshes)
    set_game_mode(world_of.get_editor_world())
    set_player_start(actors)

    # World Partition with one file per actor: the actors are separate packages, save every dirty one
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log('Santa Rita built: {} meshes of {} placed ({}; {} actors kept, {} added, {} removed), {} with '
               'collision, game mode and Player Start set'.format(
                   len(meshes), len(names), '{} imported'.format(len(imported)) if imported else 'nothing changed, import skipped',
                   reused, created, removed, collided))


main()
