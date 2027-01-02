"""Realistic people from the Microsoft Rocketbox avatars, fitted to the joints of City/WalkingBody: SK_Real_<name>.fbx and their textures.

    blender --background --factory-startup --python art/tools/build_real_people.py -- <Rocketbox folder> <output folder>

The avatars (https://github.com/microsoft/Microsoft-Rocketbox, MIT licence) have 80 bones and stand with their arms open. Here every one is
put in the rest pose of the people of the game (arms and legs hanging straight, as tall as its look), keeping only the ten bones
that the game moves: Trunk, and Thigh, Shin, Arm, Forearm of each side; head, hands, feet and face follow the nearest of them.
The poses are still written in City/WalkingBody: nothing of Rocketbox's own animations is used here.

Changed from the originals: pose, bones, a few centimetres in the length of the limbs, textures halved to 1024 px (the specular ones to 512).
Prints the rows of the table of City/PersonMesh.cpp. Then art/tools/build_people_outfits.py dresses them for winter and summer.
"""
import json
import re
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nt_art import FBX_SETTINGS  # noqa: E402

TURN = Matrix(((0, -100, 0, 0), (100, 0, 0, 0), (0, 0, 100, 0), (0, 0, 0, 1)))

# cm in City/WalkingBody.cpp, for someone 1.75 m tall: half distance of the hips, hips, shoulders, thigh, upper arm
ADULT = dict(hip=(0.095, 0.90), shoulder=1.40, thigh=0.43, arm=0.29)
CHILD = dict(hip=(0.08, 0.84), shoulder=1.34, thigh=0.40, arm=0.265)
# the folders of Rocketbox that are used, and the names here; adults are a little shorter, children are as tall as SM_Person_I … L
PEOPLE = {'Male_Adult_03': 'Man', 'Female_Adult_14': 'Woman', 'Male_Child_01': 'Boy', 'Male_Child_02': 'BoyB', 'Female_Child_01': 'Girl',
          'Female_Child_02': 'GirlB', 'Business_Female_01': 'WomanB01', 'Business_Female_02': 'WomanB02'}
PEOPLE.update({'Female_Adult_' + n: 'WomanA' + n for n in ('01', '04', '05', '07', '08', '09', '13')})
PEOPLE.update({'Male_Adult_' + n: 'ManA' + n for n in ('02', '04', '05', '06', '07', '08', '10', '12', '13', '14', '20')})
CHILD_HEIGHT = 1.28


def segment(a, b, p, q, before=None):
    """The matrix that lays the segment a-b on p-q, with the least turn after `before`; stretched along it, not across."""
    turn = before or Matrix.Identity(3)
    way = turn @ (b - a)
    turn = way.rotation_difference(q - p).to_matrix() @ turn
    along = (q - p).normalized()
    k = (q - p).length / (b - a).length
    stretch = Matrix.Identity(3) + Matrix([[along[i] * along[j] * (k - 1) for j in range(3)] for i in range(3)])
    m = (stretch @ turn).to_4x4()
    return Matrix.Translation(p) @ m @ Matrix.Translation(-a), turn


def short(bone):
    """'Bip01 L Thigh' (Bip02 in some children) -> 'L Thigh'."""
    return re.sub(r'^Bip\d+ ', '', bone)


def export(body, name, weight, joints, out):
    """Hangs the mesh (metres, Blender axes) on its nine bones and writes SK_Real_<name>.fbx; weight: of every vertex, for each bone."""
    mesh = body.data
    body.vertex_groups.clear()
    for n, w in weight.items():
        g = body.vertex_groups.new(name=n)
        for i in np.nonzero(w > 0.004)[0]:
            g.add([int(i)], float(w[i]), 'REPLACE')
    rig = bpy.data.objects.new('Root', bpy.data.armatures.new('Root'))
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for n in weight:
        b = rig.data.edit_bones.new(n)
        b.head, b.tail = joints[n], joints[n] + Vector((0, 0, 0.1))
        if n != 'Trunk':
            b.parent = rig.data.edit_bones['Trunk']
    bpy.ops.object.mode_set(mode='OBJECT')
    body.parent = rig
    body.modifiers.new('Rig', 'ARMATURE').object = rig
    body.name = mesh.name = 'SK_Real_' + name
    # as in art/tools/export_selected.py: centimetres, the front towards the X of Unreal
    mesh.transform(TURN)
    rig.data.transform(TURN)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=str(out / 'SK_Real_{}.fbx'.format(name)), **dict(FBX_SETTINGS, object_types={'MESH', 'ARMATURE'}))


def convert(source, name, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(next(source.glob('Export/*.fbx'))))
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons))
    world = np.array(body.matrix_world)
    at = {short(b.name): arm.matrix_world @ b.head_local for b in arm.data.bones}
    parent = {short(b.name): short(b.parent.name) if b.parent else None for b in arm.data.bones}
    co = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get('co', co)
    co = np.c_[co.reshape(-1, 3), np.ones(len(body.data.vertices))] @ world.T
    low, tall = co[:, 2].min(), co[:, 2].max() - co[:, 2].min()
    height = CHILD_HEIGHT if '_Child_' in source.name else round(tall * (0.96 if 'Female' in source.name else 0.98), 2)  # they all measure 1.74 or 1.81, shoes included
    k = height / tall
    size = height / 1.75
    fit = CHILD if '_Child_' in source.name else ADULT
    grow = Matrix.Scale(k, 4) @ Matrix.Translation((0, 0, -low))
    at = {n: grow @ p for n, p in at.items()}
    co = co @ np.array(grow).T
    # where each part goes
    side, fore = abs(at['L UpperArm'].x), at['L UpperArm'].y
    lift = fit['hip'][1] * size - at['L Thigh'].z
    move = {'Trunk': Matrix.Translation((0, 0, 0))}
    joints = {'Trunk': Vector((0, 0, fit['hip'][1] * size))}
    for s, x in (('L', 1), ('R', -1)):
        hip = Vector((x * fit['hip'][0] * size, 0, fit['hip'][1] * size))
        knee = hip - Vector((0, 0, fit['thigh'] * size))
        foot = Vector((hip.x, 0.02 * size, at[s + ' Foot'].z))
        move[s + '_Thigh'], t = segment(at[s + ' Thigh'], at[s + ' Calf'], hip, knee)
        move[s + '_Shin'], _t = segment(at[s + ' Calf'], at[s + ' Foot'], knee, foot, t)
        top = Vector((x * side, fore, fit['shoulder'] * size))
        elbow = top - Vector((0, 0, fit['arm'] * size))
        wrist = elbow - Vector((0, 0, (at[s + ' Hand'] - at[s + ' Forearm']).length))
        move[s + '_Arm'], t = segment(at[s + ' UpperArm'], at[s + ' Forearm'], top, elbow)
        move[s + '_Forearm'], _t = segment(at[s + ' Forearm'], at[s + ' Hand'], elbow, wrist, t)
        joints.update({s + '_Thigh': hip, s + '_Shin': knee, s + '_Arm': top, s + '_Forearm': elbow})
        # the foot stays flat on the ground, wherever the shin comes from
        move[s + '_Foot'] = Matrix.Translation(foot - at[s + ' Foot'])
    kept = {s + ' ' + a: s + '_' + b for s in 'LR' for a, b in (('Thigh', 'Thigh'), ('Calf', 'Shin'), ('Foot', 'Foot'), ('UpperArm', 'Arm'), ('Forearm', 'Forearm'))}

    def part(n):
        while n and n not in kept:
            n = parent.get(n)
        return kept.get(n, 'Trunk')
    # the trunk between hips and shoulders is stretched to the two heights
    hips, arms = at['L Thigh'].z, at['L UpperArm'].z
    names = {g.index: part(short(g.name)) for g in body.vertex_groups}
    parts = list(move)
    weight = np.zeros((len(co), len(parts)))
    for v in body.data.vertices:
        for g in v.groups:
            weight[v.index, parts.index(names[g.group])] += g.weight
    weight /= np.maximum(weight.sum(axis=1, keepdims=True), 1e-6)
    trunk = co.copy()
    up = (co[:, 2] - hips) / (arms - hips)
    trunk[:, 2] = np.where(up < 0, co[:, 2] + lift, np.where(up < 1, (hips + lift) + up * (fit['shoulder'] * size - hips - lift), co[:, 2] + fit['shoulder'] * size - arms))
    new = np.zeros((len(co), 3))
    for i, n in enumerate(parts):
        p = trunk if n == 'Trunk' else co @ np.array(move[n]).T
        new += weight[:, i:i + 1] * p[:, :3]
    mesh = body.data
    for o in list(bpy.data.objects):
        o.animation_data_clear()
    body.parent = None
    body.modifiers.clear()
    body.matrix_world = Matrix.Identity(4)
    if mesh.shape_keys:
        body.shape_key_clear()
    mesh.vertices.foreach_set('co', new.ravel())
    if mesh.has_custom_normals:
        bpy.context.view_layer.objects.active = body
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    bpy.data.objects.remove(arm)
    bones = [n for n in parts if not n.endswith('_Foot')]
    joined = {n: weight[:, parts.index(n)] + (weight[:, parts.index(n[0] + '_Foot')] if n.endswith('_Shin') else 0) for n in bones}
    for m in mesh.materials:
        m.name = 'M_Real_{}_{}'.format(name, m.name.split('_')[-1].title())
    export(body, name, joined, joints, out)
    for f in source.glob('Textures/*.tga'):
        kind = f.stem.split('_', 1)[1]
        if not re.fullmatch(r'(body|head)_(color|normal|specular)|(glasses_)?opacity_color', kind):
            continue
        im = bpy.data.images.load(str(f))
        if im.size[0] > 1024:
            small = 4 if 'specular' in kind else 2
            im.scale(im.size[0] // small, im.size[1] // small)
        im.file_format = 'PNG'
        im.save(filepath=str(out / 'T_Real_{}_{}.png'.format(name, kind.title().replace('_', ''))))
    # where the straps and the back of a backpack touch: 15 cm under the shoulders, 9 cm from the middle (at 1.75 m); arms left out
    level = (np.abs(new[:, 2] - (fit['shoulder'] - 0.15) * size) < 0.05) & (np.abs(np.abs(new[:, 0]) - 0.09 * size) < 0.03) & (weight[:, 0] > 0.5)
    chest = -new[level, 1] * 100
    row = dict(height=round(height * 100, 1), side=round(side * 100, 2), fore=round(-fore * 100, 2), back=round(float(chest.min()), 1), front=round(float(chest.max()), 1))
    print('REAL {{TEXT("SK_Real_{}"), {height}f, {side}f, {fore}f, {back}f, {front}f}}, // {}, {} triangles'.format(name, source.name, len(mesh.polygons), **row))
    return row


if __name__ == '__main__':
    src, dst = (Path(a) for a in sys.argv[sys.argv.index('--') + 1:])
    dst.mkdir(parents=True, exist_ok=True)
    table = {n: convert(next(src.glob('Assets/Avatars/*/' + folder)), n, dst) for folder, n in PEOPLE.items() if list(src.glob('Assets/Avatars/*/' + folder + '/Export/*.fbx'))}
    (dst / 'people.json').write_text(json.dumps(table, indent=1))
