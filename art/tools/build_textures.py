"""Builds every texture set of art/textures/ and the table art/materials.json (needs numpy and Pillow, not Blender).

    python art/tools/build_textures.py            # all sets (downloads the photographic ones from Poly Haven)
    python art/tools/build_textures.py GTT_Yellow # only these sets

Photographic sets come from Poly Haven (CC0, credited in docs/CREDITS.md): colour toned to the target of the exporter's
materials, OpenGL normal, ORM = Poly Haven's "arm" map (occlusion, roughness, metallic). Painted metal, glass, rubber,
lights, leaves, the facade trim sheet, the signs, the garden paving, its earth and the marble are generated here (invented details: their colours, chosen by eye
to look like Santa Rita, and every pattern in them).
"""
import io
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from trim import TRIM  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / 'art' / 'textures'
KEEP = ROOT / '.osm-cache' / 'polyhaven'  # the models of Poly Haven, not in Git
UA = {'User-Agent': 'asset-list/1.0'}

# set: (Poly Haven id, metres covered, target colour '#rrggbb' or None, strength of the toning, contrast, size)
PHOTO = {
    'Plaster_Ochre': ('painted_plaster_wall', 2.0, '#d9a66e', 1.0, 0.9, 1024),
    'Plaster_Yellow': ('painted_plaster_wall', 2.0, '#e8cf8e', 1.0, 0.9, 1024),
    'Plaster_Cream': ('painted_plaster_wall', 2.0, '#e8dabf', 1.0, 0.9, 1024),
    'Plaster_Red': ('painted_plaster_wall', 2.0, '#a34a3a', 1.0, 0.9, 1024),  # the stadium's rooms
    'Plaster_Grey': ('painted_plaster_wall', 2.0, '#bdb8ae', 1.0, 0.9, 1024),
    'Plaster_White': ('painted_plaster_wall', 2.0, '#e6e3dc', 1.0, 0.9, 1024),
    'Plaster_Sage': ('painted_plaster_wall', 2.0, '#a7bbae', 1.0, 0.9, 1024),  # piazza Santa Rita 7
    'Plaster_Blue': ('painted_plaster_wall', 2.0, '#b3c5d8', 1.0, 0.9, 1024),  # piazza Santa Rita 6
    'Plaster_Sand': ('painted_plaster_wall', 2.0, '#cdb083', 1.0, 0.9, 1024),  # the towers of via Tripoli 68 and 72
    'Brick_Turin': ('brick_wall_006', 3.0, '#a4634a', 0.6, 0.9, 2048),
    'RoofTiles_Coppi': ('clay_roof_tiles_02', 2.5, '#a85c3e', 0.55, 0.8, 2048),
    'Roof_Flat': ('tarred_gravel', 2.2, '#6f6c67', 1.0, 0.9, 1024),
    'Asphalt_City': ('asphalt_04', 4.0, '#4b4b4d', 1.0, 0.8, 2048),
    'Asphalt_Sidewalk': ('asphalt_06', 3.0, '#8a8782', 1.0, 0.9, 1024),
    'Porphyry_Cobbles': ('patterned_cobblestone', 2.5, '#7d6763', 0.9, 1.0, 2048),
    'Luserna_Stone': ('granite_tile_03', 1.8, '#8f948f', 0.9, 0.9, 1024),
    'Grass_Park': ('grass_ground', 2.5, '#56702f', 0.8, 1.0, 1024),
    'Gravel_Park': ('gravel_floor', 2.2, '#b3a68d', 0.8, 0.9, 1024),
    'Concrete_Stadium': ('concrete_wall_008', 2.7, '#a9a8a2', 1.0, 0.9, 1024),
    'Stone_Rustic': ('rough_block_wall', 3.0, '#b7a27a', 0.75, 0.75, 2048),
    'Stone_Ashlar': ('sandstone_blocks_08', 3.0, '#b9a884', 0.9, 1.0, 1024),
    'Stone_Light': ('sandstone_blocks_08', 3.0, '#cbc6b8', 1.0, 1.0, 1024),
    'Roof_Slates': ('roof_slates_03', 3.0, '#756c60', 0.9, 0.9, 1024),
    'Bark_Tilia': ('bark_brown_02', 1.0, '#5d5146', 0.85, 0.8, 1024),
    'Bark_Platanus': ('bark_platanus', 1.5, '#8d8570', 0.75, 1.1, 1024),
    # rooms: painted walls, the marble chips of the floors of schools, linoleum, wood
    'Wall_Painted': ('plastered_wall_04', 2.5, '#e9e6de', 1.0, 0.6, 1024),
    'Floor_Graniglia': ('marble_tiles', 4.0, '#c2bbad', 0.9, 0.28, 1024),
    'Floor_Linoleum': ('linoleum_brown', 2.0, '#8f9a86', 1.0, 0.9, 1024),
    'Floor_Parquet': ('herringbone_parquet', 2.0, '#a07a50', 0.4, 0.8, 1024),
    'Floor_Laminate': ('laminate_floor_02', 2.0, '#b48d61', 0.5, 0.8, 1024),
    'Wood_Bench': ('wood_planks', 1.5, '#7a5233', 0.6, 0.9, 1024),
}
# sets of the furniture of Poly Haven, UVs 0-1: (model, part of the file names, how far the blue turns to another hue)
MODEL = {
    'Room_Desk': ('SchoolDesk_01', '', 0),
    'Room_Chair': ('SchoolChair_01', '', 0),
    'Room_Chair_Red': ('SchoolChair_01', '', 140),
    'Room_Chair_Green': ('SchoolChair_01', '', -75),
    'Room_Chair_Yellow': ('SchoolChair_01', '', 180),
    'Room_Teacher_Desk': ('metal_office_desk', '', 0),
    'Room_Clock': ('wall_clock', '', 0),
    'Room_Plant_Small': ('potted_plant_04', '', 0),
    'Room_Plant_Pot': ('potted_plant_02', '_pot', 0),
    'Room_Plant_Leaves': ('potted_plant_02', '_leaves', 0),
}
# set: (colour, roughness, metallic, dirt, bump)
PAINT = {
    'Metal_DarkGreen': ('#23382c', 0.45, 0.0, 0.25, 0.25),
    'Metal_Grey': ('#8d9194', 0.42, 0.6, 0.22, 0.2),
    'Metal_Black': ('#1d1e20', 0.45, 0.2, 0.2, 0.25),
    'GTT_Yellow': ('#eed922', 0.28, 0.0, 0.08, 0.05),
    'GTT_Blue': ('#2540a6', 0.28, 0.0, 0.08, 0.05),
    'Paint_White': ('#dfe0dd', 0.32, 0.0, 0.1, 0.05),
    'Paint_Red': ('#a3211f', 0.3, 0.0, 0.08, 0.05),
    'Paint_Teal': ('#3f6f78', 0.3, 0.0, 0.08, 0.05),
    'Paint_Silver': ('#a9adb0', 0.3, 0.5, 0.06, 0.05),
    'Paint_Black': ('#17191c', 0.25, 0.0, 0.08, 0.05),
    'Paint_Blue': ('#1f3a63', 0.28, 0.1, 0.08, 0.05),
    'Road_Paint_White': ('#c9c9c4', 0.7, 0.0, 0.45, 0.3),
    'Road_Paint_Blue': ('#2f7fc4', 0.7, 0.0, 0.45, 0.3),
    'Light_Green': ('#1fbf55', 0.2, 0.0, 0.0, 0.0),
    'Light_Off_Green': ('#0c3a1c', 0.3, 0.0, 0.0, 0.0),
    'Light_Amber': ('#5a3a08', 0.3, 0.0, 0.0, 0.0),
    'Light_Off_Red': ('#4a0f0d', 0.3, 0.0, 0.0, 0.0),
    'Seat_Granata': ('#6a1c2c', 0.45, 0.0, 0.08, 0.05),
    'Panel_Granata': ('#96182a', 0.38, 0.0, 0.1, 0.06),
    'Seat_Grey': ('#aeb3b6', 0.45, 0.0, 0.05, 0.05),
    'Metal_Bronze': ('#75664a', 0.38, 0.9, 0.1, 0.05),
    'Floor_Resin': ('#6d7274', 0.32, 0.0, 0.14, 0.05),
    'Panel_Dark': ('#24272c', 0.8, 0.0, 0.08, 0.05),
    'Paint_Maroon': ('#4a2229', 0.55, 0.0, 0.12, 0.08),
    'Paint_Police': ('#3b86c8', 0.28, 0.0, 0.06, 0.05),
    'Light_Blue': ('#1f6dff', 0.2, 0.0, 0.0, 0.0),
    'Glass_Dark': ('#10161b', 0.06, 0.0, 0.02, 0.0),
    'Rubber_Black': ('#151515', 0.85, 0.0, 0.2, 0.3),
    'Light_White': ('#fff6e0', 0.2, 0.0, 0.0, 0.0),
    'Light_Red': ('#c0120e', 0.2, 0.0, 0.0, 0.0),
    'Rubber_Play': ('#8a3f33', 0.92, 0.0, 0.35, 0.6),
    'Hard_Court_Blue': ('#4f9cc9', 0.75, 0.0, 0.18, 0.35),
    'Hard_Court_Grey': ('#565a66', 0.75, 0.0, 0.18, 0.35),
    'Hard_Court_Green': ('#2f7a4f', 0.75, 0.0, 0.18, 0.35),
    'Hard_Court_Orange': ('#d9702c', 0.75, 0.0, 0.18, 0.35),
    'Windscreen_Green': ('#1f5b40', 0.9, 0.0, 0.3, 0.6),
    'Paint_Sky': ('#8fd0dc', 0.4, 0.0, 0.12, 0.08),
    'Rubber_Play': ('#8a3f33', 0.92, 0.0, 0.35, 0.6),
    'Calibration_Body': ('#35618c', 0.4, 0.0, 0.0, 0.0),
    'Calibration_Arrow': ('#f9be41', 0.3, 0.0, 0.0, 0.0),
    'Calibration_Letter': ('#f6fbff', 0.25, 0.0, 0.0, 0.0),
    'Display': ('#0b0a08', 0.25, 0.0, 0.0, 0.0),
    'Cloth_Navy': ('#27314a', 0.85, 0.0, 0.25, 0.4),
    'Cloth_Grey': ('#5e6167', 0.88, 0.0, 0.25, 0.4),
    'Cloth_Beige': ('#b49d78', 0.88, 0.0, 0.22, 0.4),
    'Cloth_Wine': ('#6b2230', 0.88, 0.0, 0.25, 0.4),
    'Cloth_Green': ('#45573f', 0.88, 0.0, 0.25, 0.4),
    'Denim': ('#3c5170', 0.9, 0.0, 0.35, 0.5),
    'Hair_Dark': ('#2a2019', 0.6, 0.0, 0.3, 0.6),
    'Hair_Grey': ('#8c8a86', 0.6, 0.0, 0.3, 0.6),
    'Plywood_Orange': ('#b06c36', 0.42, 0.0, 0.3, 0.1),
    'Paint_Green': ('#2f8f4a', 0.35, 0.0, 0.08, 0.05),
    'Glass_Bronze': ('#4d463c', 0.08, 0.35, 0.05, 0.0),
    'Skin': ('#c99a7c', 0.6, 0.0, 0.05, 0.05),
    'Skin_Fair': ('#dbb095', 0.6, 0.0, 0.05, 0.05),
    'Skin_Dark': ('#6e4632', 0.55, 0.0, 0.05, 0.05),
    'Lips': ('#a4605a', 0.45, 0.0, 0.05, 0.05),
    'Eye_White': ('#e6e2da', 0.15, 0.0, 0.0, 0.0),
    'Cloth_Black': ('#212227', 0.88, 0.0, 0.2, 0.4),
    'Cloth_White': ('#d8d5cd', 0.88, 0.0, 0.12, 0.4),
    'Cloth_Red': ('#a3342d', 0.88, 0.0, 0.22, 0.4),
    'Cloth_Sky': ('#7d9cba', 0.86, 0.0, 0.18, 0.4),
    'Hair_Brown': ('#4d3524', 0.6, 0.0, 0.3, 0.6),
    'Hair_Blond': ('#a78350', 0.6, 0.0, 0.3, 0.6),
    'Leather_Brown': ('#5a3a27', 0.45, 0.0, 0.2, 0.2),
}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def noise(size, beta, seed):
    """Tileable 1/f^beta noise, 0-1."""
    r = np.random.default_rng(seed)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(size), np.fft.fftfreq(size)))
    f[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(r.standard_normal((size, size))) / f ** (beta / 2)).real
    a = (a - a.mean()) / (a.std() * 5) + 0.5
    return np.clip(a, 0, 1)


def normal_from(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])  # OpenGL: green up (image rows go down)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def write(set_name, map_name, a, ext):
    folder = TEX / set_name
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob('T_{}_{}.*'.format(set_name, map_name)):
        old.unlink()
    img = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    path = folder / 'T_{}_{}.{}'.format(set_name, map_name, ext)
    img.save(path, **(dict(quality=93, subsampling=0) if ext == 'jpg' else dict(optimize=True)))


_cache = {}


def fetch(asset, name, size):
    key = (asset, name)
    if key not in _cache:
        res = '2k' if size > 1024 else '1k'
        url = 'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/{0}/{1}/{1}_{2}_{0}.jpg'.format(res, asset, name)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
            _cache[key] = Image.open(io.BytesIO(r.read())).convert('RGB')
    return _cache[key]


def photo(name):
    asset, _m, target, tone, contrast, size = PHOTO[name]
    a = np.asarray(fetch(asset, 'diff', size), float) / 255
    mean = a.reshape(-1, 3).mean(0)
    if target:
        t = rgb(target)
        lum = a.mean(2, keepdims=True) / mean.mean()
        toned = t * (1 + (lum - 1) * contrast)
        own = t.mean() * (1 + (a / mean.mean() - 1) * contrast)
        a = toned * tone + own * (1 - tone)
    write(name, 'BaseColor', a, 'jpg')
    write(name, 'Normal', fetch(asset, 'nor_gl', size), 'jpg')
    write(name, 'ORM', fetch(asset, 'arm', size), 'jpg')


def model(name):
    asset, part, turn = MODEL[name]

    def read(kind):
        rel = '{0}/textures/{0}{1}_{2}_1k.jpg'.format(asset, part, kind)
        if not (KEEP / rel).exists():
            url = 'https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/' + rel.replace('/textures', '')
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                (KEEP / rel).parent.mkdir(parents=True, exist_ok=True)
                (KEEP / rel).write_bytes(r.read())
        return Image.open(KEEP / rel).convert('RGB')
    base = read('diff')
    if turn:  # only the coloured shell of the chair, not its steel
        h, s, v = (np.asarray(c, float) for c in base.convert('HSV').split())
        shell = np.clip((s - 60) / 50, 0, 1)
        lift = 1 + shell * (1.1 if abs(turn) > 160 else 0.7)
        turned = [np.where(shell > 0, (h + turn * 256 / 360) % 256, h), s, np.clip(v * lift, 0, 255)]
        base = Image.merge('HSV', [Image.fromarray(c.astype(np.uint8)) for c in turned]).convert('RGB')
    if name in MASKED:
        base.putalpha(255)
    write(name, 'BaseColor', base, 'png' if name in MASKED else 'jpg')
    write(name, 'Normal', read('nor_gl'), 'jpg')
    if part:
        rough = read('rough').convert('L')
        write(name, 'ORM', Image.merge('RGB', [Image.new('L', rough.size, 255), rough, Image.new('L', rough.size, 0)]), 'jpg')
    else:
        write(name, 'ORM', read('arm'), 'jpg')


def paint(name):
    colour, rough, metal, dirt, bump = PAINT[name]
    s = 256
    big, fine = noise(s, 2.2, sum(map(ord, name))), noise(s, 0.6, 7)
    a = rgb(colour) * (1 - dirt * (0.55 * big[..., None] + 0.25 * fine[..., None]) + dirt * 0.4)
    write(name, 'BaseColor', a, 'png')
    write(name, 'Normal', normal_from(fine, bump), 'png')
    write(name, 'ORM', np.dstack([np.ones((s, s)), np.clip(rough + (big - 0.5) * dirt, 0.03, 1), np.full((s, s), metal)]), 'png')




def trim():
    s, px = 1024, 512
    base, height = np.zeros((s, s, 3)), np.zeros((s, s))
    rough, metal = np.full((s, s), 0.8), np.zeros((s, s))
    big, fine = noise(s, 2.0, 3), noise(s, 0.8, 4)
    v = (s - 0.5 - np.arange(s))[:, None] / px * np.ones((1, s))  # metres from the bottom
    u = np.ones((s, 1)) * (np.arange(s)[None, :] + 0.5) / px

    def put(name, colour, r, m=0.0, dirt=0.2, bump=0.15, h=None):
        lo, hi = TRIM[name]
        k = (v >= lo) & (v < hi)
        c = rgb(colour) * (1 - dirt * (big + fine * 0.5 - 0.6))[..., None]
        base[k] = c[k]
        rough[k] = np.clip(r + (big[k] - 0.5) * 0.15, 0.03, 1)
        metal[k] = m
        height[k] = (fine * bump + (h if h is not None else 0))[k]
    put('glass', '#141d24', 0.07, dirt=0.35, bump=0.0)
    slat = 0.05  # roller shutter: slats of 5 cm
    f = np.mod(v, slat) / slat
    put('shutter', '#b9ae98', 0.5, dirt=0.3, h=np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1)) * 3)
    lo, hi = TRIM['shutter']
    k = (v >= lo) & (v < hi) & (f < 0.12)
    base[k] *= 0.45
    put('frame', '#dcd9d0', 0.45, dirt=0.2)
    put('railing', '#3b4046', 0.45, 0.4, dirt=0.25)
    put('slab', '#aaa59b', 0.9, dirt=0.45, bump=0.6)
    put('stone', '#8b8f8b', 0.6, dirt=0.35, bump=0.3, h=-3.0 * (np.mod(u, 0.5) < 0.006))
    grain = noise(s, 1.2, 9)
    grain = np.repeat(grain[:, ::16], 16, 1)[:, :s]
    put('door', '#5a3a22', 0.4, dirt=0.3)
    lo, hi = TRIM['door']
    k = (v >= lo) & (v < hi)
    base[k] *= (0.75 + 0.5 * grain[k])[:, None]
    put('dark', '#26282b', 0.35, 0.5, dirt=0.2)
    write('Facade_Trim', 'BaseColor', base, 'png')
    write('Facade_Trim', 'Normal', normal_from(height, 1.0), 'png')
    write('Facade_Trim', 'ORM', np.dstack([np.ones((s, s)), rough, metal]), 'png')


# ---- leaves: a card with a small branch, alpha = leaf shape ----

def leaf_outline(kind):
    t = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    if kind == 'tilia':  # heart-shaped, pointed tip
        r = 0.5 * (1 - 0.18 * np.cos(t) + 0.16 * np.abs(np.sin(t)) - 0.05 * np.cos(2 * t))
        x, y = r * np.sin(t) * 0.92, -r * np.cos(t)
        tip = np.exp(-((t - np.pi) / 0.22) ** 2) * 0.22
        return np.stack([x, y + tip], 1)
    if kind == 'celtis':  # nettle tree: narrow, wider near the stem, long drawn-out tip
        r = 0.5 * (1 - 0.10 * np.cos(t))
        x, y = r * np.sin(t) * 0.62, -r * np.cos(t)
        return np.stack([x + 0.05 * y, y + np.exp(-((t - np.pi) / 0.16) ** 2) * 0.30], 1)
    if kind == 'prunus':  # cherry plum: small plain oval
        return np.stack([0.5 * np.sin(t) * 0.60, -0.5 * np.cos(t)], 1)
    if kind == 'salix':  # rosemary willow: a narrow blade
        return np.stack([0.5 * np.sin(t) * 0.17, -0.5 * np.cos(t)], 1)
    if kind == 'quercus':  # English oak: long, narrow at the stem, round lobes
        y = -np.cos(t)
        w = (0.20 + 0.12 * y) * (1 + 0.32 * np.cos(y * 11)) * np.abs(np.sin(t)) ** 0.7 * 1.25
        return np.stack([np.sign(np.sin(t)) * w, 0.5 * y], 1)
    if kind == 'aesculus':  # horse chestnut: seven leaflets like a hand
        lobes = np.abs(np.cos(3.5 * (t - np.pi))) ** 1.1
        r = (0.10 + 0.42 * lobes) * (1 - 0.55 * np.exp(-(np.minimum(t, 2 * np.pi - t) / 0.8) ** 2))
        return np.stack([r * np.sin(t), -r * np.cos(t)], 1)
    if kind == 'acer':  # Norway maple: five wide lobes, shallow bays
        lobes = np.abs(np.cos(2.5 * (t - np.pi))) ** 1.6
        r = (0.33 + 0.20 * lobes) * (1 - 0.40 * np.exp(-(np.minimum(t, 2 * np.pi - t) / 0.4) ** 2))
        return np.stack([r * np.sin(t) * 1.08, -r * np.cos(t)], 1)
    # plane tree: five pointed lobes
    lobes = np.maximum(0, np.cos(2.5 * (t - np.pi))) ** 1.3
    r = (0.24 + 0.36 * lobes) * (1 - 0.35 * np.exp(-(np.minimum(t, 2 * np.pi - t) / 0.5) ** 2))
    return np.stack([r * np.sin(t), -r * np.cos(t)], 1)


LEAF_SIZE = {'tilia': 1.0, 'celtis': 1.15, 'prunus': 0.95, 'quercus': 1.25, 'aesculus': 2.0, 'salix': 1.7, 'acer': 1.35}


def leaves(name, kind, colour, count, seed):
    s = 1024
    rng = np.random.default_rng(seed)
    img = Image.new('RGBA', (s, s), (*(int(c * 255) for c in rgb(colour) * 0.8), 0))
    hgt = Image.new('L', (s, s), 128)
    d, dh = ImageDraw.Draw(img), ImageDraw.Draw(hgt)
    shape = leaf_outline(kind)
    stem = (82, 66, 46, 255)
    twigs = [((s / 2, s), (s / 2 + rng.uniform(-40, 40), s * 0.12))]
    for k in range(7):
        y = s * (0.82 - 0.1 * k)
        side = 1 if k % 2 else -1
        twigs.append(((s / 2, y), (s / 2 + side * s * rng.uniform(0.25, 0.4), y - s * rng.uniform(0.1, 0.2))))
    for a, b in twigs:
        d.line([a, b], fill=stem, width=7)
    spots = []
    for i in range(count):
        a, b = twigs[i % len(twigs)]
        t = rng.uniform(0.25, 1.05)
        spots.append((a[0] + (b[0] - a[0]) * t + rng.normal(0, 70), a[1] + (b[1] - a[1]) * t + rng.normal(0, 60)))
    for i, (x, y) in enumerate(spots):
        size = s * rng.uniform(0.055, 0.085) * LEAF_SIZE.get(kind, 1.15)
        x, y = np.clip([x, y], size * 0.62, s - size * 0.62)
        ang = np.arctan2(x - s / 2, -(y - s * 0.62)) + rng.normal(0, 0.5)
        c, q = np.cos(ang), np.sin(ang)
        pts = shape * size
        poly = [(x + px * c - py * q * -1 * -1, y - (py * c + px * q)) for px, py in pts]
        shade = rgb(colour) * rng.uniform(0.62, 1.3) * np.array([rng.uniform(0.9, 1.15), 1, rng.uniform(0.8, 1.1)])
        d.polygon(poly, fill=(*(int(v) for v in np.clip(shade, 0, 1) * 255), 255))
        dh.polygon(poly, fill=int(rng.uniform(90, 230)))
        tip = (x - (0.45 * size) * -q * -1, y - 0.45 * size * c)
        root = (x + (0.4 * size) * -q * -1, y + 0.4 * size * c)
        vein = (*(int(v) for v in np.clip(shade * 1.35, 0, 1) * 255), 255)
        d.line([root, tip], fill=vein, width=3)
    # bleed the colour under the transparent pixels so mip-maps have no dark fringe
    rgbim, alpha = img.convert('RGB'), img.getchannel('A')
    fill = Image.new('RGB', (s, s), tuple(int(c * 255) for c in rgb(colour) * 0.85))
    out = Image.composite(rgbim, fill, alpha)
    out.putalpha(alpha)
    write(name, 'BaseColor', out, 'png')
    h = np.asarray(hgt.filter(ImageFilter.GaussianBlur(3)), float) / 255
    write(name, 'Normal', normal_from(h, 3.0), 'jpg')
    one = np.ones((s // 4, s // 4))
    write(name, 'ORM', np.dstack([one, one * 0.62, one * 0]), 'png')


def bark(name, colour, seed):
    """Smooth barks, drawn: the grey of the nettle tree with fine wrinkles, the red-brown of the cherry plum with its rings."""
    s = 512
    y, x = np.mgrid[0:s, 0:s] / s
    big, fine = noise(s, 2.4, seed), noise(s, 1.0, seed + 1)
    if name == 'Bark_Prunus':
        rings = noise(s, 1.6, seed + 2)
        wide = np.mean([np.roll(rings, k, 1) for k in range(-32, 33, 2)], axis=0)  # stretched round the trunk
        rings = np.clip((wide - wide.mean()) / wide.std() * 0.6 - 0.35, 0, 1)
        height = 0.5 * fine + 0.5 * rings
        tone = 0.72 + 0.35 * big + 0.45 * rings
    else:
        wave = 0.5 + 0.5 * np.sin(2 * np.pi * (10 * x + 1.5 * big + 0.25 * np.sin(2 * np.pi * 3 * y)))
        height = 0.6 * fine + 0.4 * wave ** 6
        tone = 0.70 + 0.45 * big + 0.12 * fine - 0.10 * wave ** 6
    write(name, 'BaseColor', rgb(colour) * tone[..., None], 'jpg')
    write(name, 'Normal', normal_from(height, 3.0), 'jpg')
    write(name, 'ORM', np.dstack([0.75 + 0.25 * height, 0.82 + 0.1 * fine, 0 * fine]), 'jpg')


def font(px):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf', 'DejaVuSans-Bold.ttf'):
        try:
            return ImageFont.truetype(f, px)
        except OSError:
            pass
    return ImageFont.load_default(px)


def sign(name):
    """Stop panel (0.72 x 1.10 m on a 1.2 m tile): dark frame, lines served, list of stops, name of the stop.
    Generic text: the lines are those of the district (4 and 10), the stops of the list are bars, no logo."""
    s = 1024
    k = s / 1.2
    w, h = int(0.72 * k), int(1.10 * k)
    img = Image.new('RGB', (s, s), '#23282a')
    d = ImageDraw.Draw(img)
    top = s - h
    d.rectangle([0, top, w, s], fill='#1f2527')
    d.rectangle([26, top + 24, w - 26, s - 120], fill='#e6dfb4')
    for i, line in enumerate(('4', '10')):
        c = (105 + 120 * i, top + 92)
        d.ellipse([c[0] - 50, c[1] - 50, c[0] + 50, c[1] + 50], fill='#f4f1e0', outline='#2a2a28', width=7)
        d.text(c, line, font=font(58), fill='#1d1d1c', anchor='mm')
    d.text((w - 50, top + 92), 'TRAM', font=font(46), fill='#2540a6', anchor='rm')
    rng = np.random.default_rng(4)
    for col in range(2):
        x = 64 + col * (w // 2 - 24)
        d.line([x, top + 178, x, s - 150], fill='#2540a6' if col == 0 else '#b8281f', width=7)
        for r in range(17):
            y = top + 184 + r * 34
            if y > s - 150:
                break
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill='#1d1d1c')
            d.rectangle([x + 20, y - 6, x + 20 + int(rng.integers(90, 200)), y + 5], fill='#4a4838')
    d.rectangle([26, s - 104, w - 26, s - 26], fill='#2540a6')
    d.text((w / 2, s - 65), 'FERMATA', font=font(56), fill='white', anchor='mm')
    write(name, 'BaseColor', img, 'png')
    one = np.ones((64, 64))
    write(name, 'ORM', np.dstack([one, one * 0.3, one * 0]), 'png')


def clock():
    """Clock dial (2.7 m): white face, dark Arabic numerals and hands, ten past ten."""
    s = 512
    img = Image.new('RGB', (s, s), '#e4e3dc')
    d = ImageDraw.Draw(img)
    c = s / 2
    d.ellipse([10, 10, s - 10, s - 10], outline='#3a3a38', width=6)
    for m in range(60):
        a = np.pi * m / 30
        r0 = c - (34 if m % 5 == 0 else 26)
        d.line([c + r0 * np.sin(a), c - r0 * np.cos(a), c + (c - 18) * np.sin(a), c - (c - 18) * np.cos(a)], fill='#2b2b2a', width=6 if m % 5 == 0 else 2)
    for h in range(1, 13):
        a = np.pi * h / 6
        d.text((c + 178 * np.sin(a), c - 178 * np.cos(a)), str(h), font=font(50), fill='#2b2b2a', anchor='mm')
    for a, length, w in ((np.pi * (10 + 1 / 6) / 6, 110, 15), (np.pi / 3, 165, 10)):
        d.line([c - 24 * np.sin(a), c + 24 * np.cos(a), c + length * np.sin(a), c - length * np.cos(a)], fill='#1d1d1c', width=w)
    d.ellipse([c - 14, c - 14, c + 14, c + 14], fill='#1d1d1c')
    write('Clock_Face', 'BaseColor', img, 'png')
    one = np.ones((64, 64))
    write('Clock_Face', 'ORM', np.dstack([one, one * 0.35, one * 0]), 'png')


def paving():
    """Interlocking concrete blocks, 20 x 10 cm in staggered rows, grey-brown and worn (paths of the gardens)."""
    s, metres = 1024, 2.0
    y, x = np.mgrid[0:s, 0:s] * (metres / s)
    row = np.floor(y / 0.1).astype(int)
    u = np.mod(x + 0.1 * (row % 2) + 0.012 * np.sin(y * 2 * np.pi / 0.1), metres)  # the wavy side of the blocks
    col = np.floor(u / 0.2).astype(int)
    gap = np.minimum(np.minimum(np.mod(u, 0.2), 0.2 - np.mod(u, 0.2)), np.minimum(np.mod(y, 0.1), 0.1 - np.mod(y, 0.1)))
    top = np.clip(gap / 0.008, 0, 1)
    tone = np.random.default_rng(21).uniform(0.86, 1.12, (20, 10))[row % 20, col % 10]
    big, fine = noise(s, 2.2, 22), noise(s, 0.5, 23)
    a = rgb('#8f8376') * (tone * (0.72 + 0.3 * big + 0.25 * fine) * (0.5 + 0.5 * top))[..., None]
    write('Paving_Blocks', 'BaseColor', a, 'jpg')
    write('Paving_Blocks', 'Normal', normal_from(top * 2.2 + fine * 0.5, 1.0), 'jpg')
    write('Paving_Blocks', 'ORM', np.dstack([0.6 + 0.4 * top, np.clip(0.8 + 0.2 * fine, 0, 1), 0 * top]), 'jpg')


def ground():
    """Bare earth under the plane trees: thin dry grass, pebbles and some fallen leaves."""
    s, metres = 1024, 3.0
    rng = np.random.default_rng(31)
    big, mid, fine = noise(s, 2.4, 32), noise(s, 1.3, 33), noise(s, 0.2, 34)
    grass = np.clip((big - 0.5) * 4 + 0.35 + (fine - 0.5) * 1.5, 0, 1)[..., None]
    a = (rgb('#8d7657') * (1 - grass) + rgb('#77784a') * grass) * (0.62 + 0.45 * mid + 0.3 * fine)[..., None]
    height = mid * 1.5 + fine * 0.8
    t = np.linspace(-np.pi, np.pi, 181)  # five pointed lobes and a stalk
    outline = 0.34 + sum(k * np.exp(-np.abs(t - c) / 0.2) for c, k in ((0, 0.66), (0.95, 0.56), (-0.95, 0.56), (1.9, 0.34), (-1.9, 0.34)))
    outline += 0.75 * (np.abs(t) > 3.08)
    yy, xx = np.mgrid[0:s, 0:s]
    for _ in range(70):
        cx, cy, size, turn = rng.uniform(0, s), rng.uniform(0, s), rng.uniform(0.06, 0.11) * s / metres, rng.uniform(0, 2 * np.pi)
        dx, dy = np.mod(xx - cx + s / 2, s) - s / 2, np.mod(yy - cy + s / 2, s) - s / 2
        k = np.hypot(dx, dy) < size * np.interp(np.mod(np.arctan2(dx, -dy) + turn, 2 * np.pi) - np.pi, t, outline)
        colour = rgb(['#9a6a38', '#7d5430', '#b08a4c'][int(rng.integers(3))]) * rng.uniform(0.8, 1.15)
        a[k] = (colour * (0.8 + 0.4 * mid[..., None]))[k]
        height[k] = 2.6 + 0.4 * mid[k]
    write('Ground_Planes', 'BaseColor', a, 'jpg')
    write('Ground_Planes', 'Normal', normal_from(height, 1.0), 'jpg')
    write('Ground_Planes', 'ORM', np.dstack([0.75 + 0.25 * mid, 0.88 + 0.1 * fine, 0 * mid]), 'jpg')


def marble():
    """White marble with soft grey veins (name plates of the gardens)."""
    s = 512
    a, b = noise(s, 2.6, 41), noise(s, 2.0, 42)
    vein = np.exp(-np.abs(a - 0.5) * 38) * 0.6 + np.exp(-np.abs(b - 0.47) * 60) * 0.4
    write('Marble_White', 'BaseColor', rgb('#e3e3e1') * (1 - 0.34 * vein * (0.4 + b) - 0.05 * a)[..., None], 'jpg')
    write('Marble_White', 'ORM', np.dstack([0 * a + 1, 0.35 + 0.15 * b, 0 * a]), 'jpg')


def travertine():
    """Travertine cladding: upright slabs 40 cm wide, veins and small holes along the height (via San Marino 11)."""
    s = 1024
    rng = np.random.default_rng(51)

    def grain(beta, stretch):  # noise drawn out along the height, seamless
        fx, fy = np.meshgrid(np.fft.fftfreq(s) * s, np.fft.fftfreq(s) * s)
        f = np.hypot(fx, fy * stretch)
        f[0, 0] = 1
        n = np.fft.ifft2(np.fft.fft2(rng.normal(size=(s, s))) / f ** (beta / 2)).real
        return (n - n.min()) / (n.max() - n.min())
    vein, fine, stain = grain(1.5, 14), grain(0.5, 9), grain(2.4, 3)
    x = np.arange(s) / s * 3
    joint = np.minimum(np.mod(x, 1), 1 - np.mod(x, 1))[None, :] * 0.4 < 0.0035
    tone = np.array([0.97, 1.03, 1.0])[np.floor(x).astype(int)][None, :]
    holes = np.clip((fine - 0.74) * 12, 0, 1)
    a = rgb('#cbc3b2') * (tone * (0.66 + 0.45 * vein + 0.12 * fine + 0.12 * stain) * (1 - 0.35 * holes) * (1 - 0.5 * joint))[..., None]
    write('Travertine', 'BaseColor', a, 'jpg')
    write('Travertine', 'Normal', normal_from(0.6 * vein - 0.8 * holes - 2.0 * joint, 1.0), 'jpg')
    write('Travertine', 'ORM', np.dstack([1 - 0.4 * joint - 0.3 * holes, 0.55 + 0.25 * vein, 0 * vein]), 'jpg')


def cedar():
    """A flat spray of cedar: thin twigs with tufts of short needles."""
    s = 1024
    rng = np.random.default_rng(61)
    base = rgb('#40583f')
    a = np.dstack([np.ones((s, s, 1)) * base * 0.85, np.zeros((s, s))])  # the colour goes on under the cut: no dark fringe
    height = np.full((s, s), 0.5)

    def line(p, q, colour, h, half):
        n = int(np.hypot(q[0] - p[0], q[1] - p[1])) + 1
        t = np.linspace(0, 1, n)
        for dx in range(-half, half + 1):
            for dy in range(-half, half + 1):
                x = np.clip(p[0] + (q[0] - p[0]) * t + dx, 2, s - 3).astype(int)
                y = np.clip(p[1] + (q[1] - p[1]) * t + dy, 2, s - 3).astype(int)
                a[y, x, :3], a[y, x, 3], height[y, x] = colour, 1, h
    twigs = [((s / 2, s), (s / 2 + 15, s * 0.05))]
    for k in range(13):
        y, side = s * (0.93 - 0.066 * k), 1 if k % 2 else -1
        reach = s * (0.46 - 0.022 * k) * rng.uniform(0.85, 1.0)
        twigs.append(((s / 2, y), (s / 2 + side * reach, y - reach * rng.uniform(0.25, 0.5))))
    for p, q in twigs:
        line(p, q, rgb('#4a3c2e'), 0.3, 4)
    for p, q in twigs:
        n = int(np.hypot(q[0] - p[0], q[1] - p[1]) / 15)
        for i in range(n + 1):
            x, y = p[0] + (q[0] - p[0]) * i / n + rng.normal(0, 5), p[1] + (q[1] - p[1]) * i / n + rng.normal(0, 5)
            shade = base * rng.uniform(0.65, 1.45) * np.array([rng.uniform(0.9, 1.1), 1, rng.uniform(0.9, 1.25)])
            for t in rng.uniform(0, 2 * np.pi, 26):
                r = rng.uniform(24, 44)
                line((x, y), (x + r * np.cos(t), y + r * np.sin(t)), np.clip(shade * rng.uniform(0.85, 1.15), 0, 1), rng.uniform(0.35, 0.9), 2)
    write('Leaves_Cedrus', 'BaseColor', a, 'png')
    write('Leaves_Cedrus', 'Normal', normal_from(height, 1.0), 'jpg')
    one = np.ones((s // 4, s // 4))
    write('Leaves_Cedrus', 'ORM', np.dstack([one, one * 0.7, one * 0]), 'png')


def clay():
    """Red clay of a tennis court: fine crushed brick, the marks of the drag net, damp patches."""
    s = 1024
    big, mid, fine = noise(s, 2.6, 71), noise(s, 1.4, 72), noise(s, 0.2, 73)
    x = np.arange(s) / s
    drag = 0.5 + 0.5 * np.sin(2 * np.pi * (96 * x[None, :] + 1.5 * np.sin(2 * np.pi * x)[:, None]))
    a = rgb('#b9673f') * (0.80 + 0.22 * big + 0.12 * mid + 0.16 * fine + 0.035 * drag)[..., None]
    write('Clay_Court', 'BaseColor', a, 'jpg')
    write('Clay_Court', 'Normal', normal_from(fine * 0.5 + drag * 0.12, 0.8), 'jpg')
    write('Clay_Court', 'ORM', np.dstack([0 * big + 1, 0.86 + 0.12 * fine, 0 * big]), 'jpg')


def turf(name='Turf_Sport', colour='#3a6e3c'):
    """Grass of a playing field, mown short: upright blades with a little sand between them."""
    s = 1024
    rng = np.random.default_rng(81)
    fx, fy = np.meshgrid(np.fft.fftfreq(s) * s, np.fft.fftfreq(s) * s)
    f = np.hypot(fx, fy * 5)
    f[0, 0] = 1
    blades = np.fft.ifft2(np.fft.fft2(rng.normal(size=(s, s))) / f ** 0.35).real
    blades = np.clip(blades / (blades.std() * 5) + 0.5, 0, 1)
    big = noise(s, 2.4, 82)
    a = rgb(colour) * (0.55 + 0.7 * blades + 0.2 * big)[..., None]
    write(name, 'BaseColor', a, 'jpg')
    write(name, 'Normal', normal_from(blades, 1.6), 'jpg')
    write(name, 'ORM', np.dstack([0.6 + 0.4 * blades, 0.9 + 0 * big, 0 * big]), 'jpg')


def water(name, colour, seed):
    """Water of a pool seen from above: the colour of the bottom, the net of light on it, small waves."""
    s = 1024
    warp, warp2, fine = noise(s, 2.6, seed), noise(s, 2.6, seed + 1), noise(s, 2.0, seed + 2)
    y, x = np.mgrid[0:s, 0:s] / s
    net = np.zeros((s, s))
    for k, (i, j) in enumerate(((5, 2), (-3, 5), (2, -6), (6, 5))):
        net += np.abs(np.sin(np.pi * (i * x + j * y) + 7 * warp + 5 * warp2 * (k + 1) / 2))
    light = np.clip(1 - np.abs(net / 4 - 0.63) * 9, 0, 1) ** 2
    write(name, 'BaseColor', rgb(colour) * (0.86 + 0.16 * warp + 0.22 * light)[..., None], 'jpg')
    write(name, 'Normal', normal_from(noise(s, 3.2, seed + 3) * 6 + fine * 0.8, 1.2), 'jpg')
    write(name, 'ORM', np.dstack([1 + 0 * warp, 0.05 + 0 * warp, 0 * warp]), 'png')


def panes(name, colour, seed):
    """Panes of coloured glass between thin black bars, no two of the same tone."""
    s, n = 512, 3
    y, x = np.mgrid[0:s, 0:s] / s * n
    tone = np.random.default_rng(seed).uniform(0.78, 1.12, (n, n))[y.astype(int), x.astype(int)]
    bar = np.minimum(np.minimum(y % 1, 1 - y % 1), np.minimum(x % 1, 1 - x % 1)) < 0.025
    a = rgb(colour) * (tone * (0.9 + 0.2 * noise(s, 2.2, seed)))[..., None]
    write(name, 'BaseColor', np.where(bar[..., None], 0.05, a), 'jpg')
    write(name, 'Normal', normal_from(np.where(bar, 1.0, 0.1 * noise(s, 2.0, seed + 1)), 1.0), 'jpg')
    write(name, 'ORM', np.dstack([np.ones((s, s)), np.where(bar, 0.6, 0.15), np.zeros((s, s))]), 'png')


def fair_concrete():
    """Light concrete with the marks of the boards."""
    s = 1024
    big, fine = noise(s, 2.4, 221), noise(s, 1.2, 222)
    x = np.arange(s) / s * 12
    joint = np.clip(1 - np.abs(x % 1 - 0.5) * 60, 0, 1)[None, :] * np.ones((s, 1))
    board = np.random.default_rng(223).uniform(-0.02, 0.02, 12)[x.astype(int)][None, :]
    write('Concrete_Fair', 'BaseColor', rgb('#b9b6ad') * (0.9 + 0.14 * big + 0.05 * fine + board - 0.05 * joint)[..., None], 'jpg')
    write('Concrete_Fair', 'Normal', normal_from(fine * 0.3 - joint * 0.5, 1.0), 'jpg')
    write('Concrete_Fair', 'ORM', np.dstack([np.ones((s, s)), 0.82 + 0.1 * fine, np.zeros((s, s))]), 'png')


def copper_roof():
    """Old copper sheets with standing seams, green."""
    s = 1024
    big, fine = noise(s, 2.6, 231), noise(s, 1.4, 232)
    x = np.arange(s) / s * 4
    seam = np.clip(1 - np.abs(x % 1 - 0.5) * 25, 0, 1)[None, :] * np.ones((s, 1))
    write('Roof_Copper', 'BaseColor', rgb('#7fa896') * (0.82 + 0.26 * big + 0.08 * fine - 0.12 * seam)[..., None], 'jpg')
    write('Roof_Copper', 'Normal', normal_from(seam + 0.1 * fine, 1.5), 'jpg')
    write('Roof_Copper', 'ORM', np.dstack([np.ones((s, s)), 0.6 + 0.2 * big, np.zeros((s, s))]), 'png')


def tiles(name, colour, joint, nx, ny, seed, rough=0.18):
    """Ceramic tiles, nx by ny, with their joints."""
    s = 1024
    y, x = np.mgrid[0:s, 0:s] / s
    u, v = x * nx, y * ny
    tone = np.random.default_rng(seed).uniform(0.95, 1.04, (ny, nx))[v.astype(int), u.astype(int)]
    gap = np.minimum(np.minimum(u % 1, 1 - u % 1) / nx, np.minimum(v % 1, 1 - v % 1) / ny) < 0.0024
    a = rgb(colour) * (tone * (0.95 + 0.1 * noise(s, 2.4, seed)))[..., None]
    write(name, 'BaseColor', np.where(gap[..., None], rgb(joint), a), 'jpg')
    write(name, 'Normal', normal_from(np.where(gap, 0.0, 1.0), 0.8), 'jpg')
    write(name, 'ORM', np.dstack([np.where(gap, 0.8, 1.0), np.where(gap, 0.9, rough), np.zeros((s, s))]), 'png')


def glulam(name, colour, n, seed):
    """Varnished timber in n boards per metre: glued beams, floor of a gym."""
    s = 1024
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:s, 0:s] / s
    row = (y * n).astype(int)
    fx, fy = np.meshgrid(np.fft.fftfreq(s) * s, np.fft.fftfreq(s) * s)
    f = np.hypot(fx * 7, fy)
    f[0, 0] = 1
    grain = np.fft.ifft2(np.fft.fft2(rng.normal(size=(s, s))) / f ** 1.1).real
    grain = np.clip(grain / (grain.std() * 5) + 0.5, 0, 1)
    seam = np.minimum(y * n % 1, 1 - y * n % 1) < 0.03
    a = rgb(colour) * (rng.uniform(0.88, 1.1, n)[row] * (0.78 + 0.42 * grain))[..., None]
    write(name, 'BaseColor', np.where(seam[..., None], a * 0.62, a), 'jpg')
    write(name, 'Normal', normal_from(np.where(seam, 0.0, 0.7 + 0.3 * grain), 0.6), 'jpg')
    write(name, 'ORM', np.dstack([np.ones((s, s)), 0.42 + 0.2 * grain, np.zeros((s, s))]), 'png')


def polycarbonate():
    """Multiwall sheets, translucent: ribs 4 cm apart. The masked set lets the light through (nothing is cut)."""
    s = 512
    u = np.arange(s) / s * 25
    rib = np.clip(1 - np.abs(np.mod(u, 1) - 0.5) * 9, 0, 1)[None, :] * np.ones((s, 1))
    big = noise(s, 2.4, 91)
    a = rgb('#d3dcdd') * (0.9 + 0.12 * big - 0.12 * rib)[..., None]
    write('Polycarbonate', 'BaseColor', np.dstack([a, np.ones((s, s))]), 'png')
    write('Polycarbonate', 'Normal', normal_from(rib, 0.6), 'jpg')
    write('Polycarbonate', 'ORM', np.dstack([np.ones((s, s)), 0.35 + 0.2 * big, 0 * big]), 'png')


def chain_link():
    """Green wire mesh of the court fences: diamonds of 6 cm, 40 cm of it."""
    s, n = 1024, 7
    y, x = np.mgrid[0:s, 0:s] / s * n
    d = np.minimum(*(np.abs(np.mod(v, 1) - 0.5) for v in (x + y, x - y)))
    wire = np.clip(1 - d / 0.055, 0, 1)
    base = rgb('#2b5a40')
    a = np.dstack([np.ones((s, s, 1)) * base, (wire > 0.08) * 1.0])
    write('Chain_Link', 'BaseColor', a, 'png')
    write('Chain_Link', 'Normal', normal_from(wire, 2.0), 'jpg')
    write('Chain_Link', 'ORM', np.dstack([1 + 0 * wire, 0.5 + 0 * wire, 0 * wire]), 'png')


def beech():
    """A spray of copper beech: oval leaves, dark purple with some bronze, along thin twigs."""
    s = 1024
    rng = np.random.default_rng(101)
    base = rgb('#4a2b33')
    a = np.dstack([np.ones((s, s, 1)) * base * 0.85, np.zeros((s, s))])
    height = np.full((s, s), 0.4)
    yy, xx = np.mgrid[0:s, 0:s]

    def leaf(x, y, turn, size, colour):
        r = int(size) + 2
        y0, y1, x0, x1 = max(2, int(y) - r), min(s - 2, int(y) + r), max(2, int(x) - r), min(s - 2, int(x) + r)
        if y1 <= y0 or x1 <= x0:
            return
        dx, dy = xx[y0:y1, x0:x1] - x, yy[y0:y1, x0:x1] - y
        u, v = (dx * np.cos(turn) + dy * np.sin(turn)) / size, (-dx * np.sin(turn) + dy * np.cos(turn)) / size
        hit = (np.abs(u) < 1) & (np.abs(v) < 0.6 * np.clip(1 - u ** 2, 0, 1) ** 0.8)
        shade = 1 - 0.25 * np.abs(v) + 0.35 * (np.abs(v) < 0.03)
        a[y0:y1, x0:x1, :3][hit] = np.clip(colour * shade[..., None], 0, 1)[hit]
        a[y0:y1, x0:x1, 3][hit] = 1
        height[y0:y1, x0:x1][hit] = (0.5 + 0.4 * np.abs(v))[hit]
    twigs = [((s / 2, s), (s / 2 + 20, s * 0.08))]
    for k in range(9):
        y, side = s * (0.9 - 0.085 * k), 1 if k % 2 else -1
        reach = s * (0.42 - 0.025 * k)
        twigs.append(((s / 2, y), (s / 2 + side * reach, y - reach * rng.uniform(0.3, 0.6))))
    for p, q in twigs:
        for t in np.linspace(0, 1, 400):
            leaf(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, 0, 5, rgb('#3b2e28'))
    for i in range(420):
        p, q = twigs[i % len(twigs)]
        t = rng.uniform(0.15, 1.05)
        x, y = p[0] + (q[0] - p[0]) * t + rng.normal(0, 34), p[1] + (q[1] - p[1]) * t + rng.normal(0, 34)
        colour = base * rng.uniform(0.6, 1.45) * np.array([rng.uniform(0.95, 1.25), rng.uniform(0.85, 1.2), 1])
        leaf(np.clip(x, 40, s - 40), np.clip(y, 40, s - 40), rng.uniform(0, np.pi), rng.uniform(26, 40), colour)
    write('Leaves_Fagus', 'BaseColor', a, 'png')
    write('Leaves_Fagus', 'Normal', normal_from(height, 2.0), 'jpg')
    one = np.ones((s // 4, s // 4))
    write('Leaves_Fagus', 'ORM', np.dstack([one, one * 0.55, one * 0]), 'png')


def rubble():
    """The rough stone between the brick piers of the Poveri Vecchi palace: Stone_Rustic (same photo), darker and browner."""
    for name in ('BaseColor', 'Normal', 'ORM'):
        img = np.asarray(Image.open(TEX / 'Stone_Rustic' / 'T_Stone_Rustic_{}.jpg'.format(name)).convert('RGB').resize((1024, 1024)), float) / 255
        if name == 'BaseColor':
            grey = img.mean(axis=2, keepdims=True)
            img = rgb('#8a7462') * (0.45 + 0.55 * grey / grey.mean()) * 0.75 + img * 0.18
        write('Stone_Rubble', name, img, 'jpg')


def brick_toned(target, colour):
    """Brick_Turin (same photo) in another colour: pinkish for via San Marino 119-121, brown for corso Orbassano 126, sand for corso Giambone 46."""
    for name in ('BaseColor', 'Normal', 'ORM'):
        img = np.asarray(Image.open(TEX / 'Brick_Turin' / 'T_Brick_Turin_{}.jpg'.format(name)).convert('RGB').resize((1024, 1024)), float) / 255
        if name == 'BaseColor':
            grey = img.mean(axis=2, keepdims=True)
            img = rgb(colour) * (0.35 + 0.65 * grey / grey.mean())
        write(target, name, img, 'jpg')


def mosaic():
    """Marble mosaic of the School of Management: pale tesserae of 2 cm laid by hand, a dark one now and then."""
    s, metres, n = 1024, 2.0, 96
    y, x = np.mgrid[0:s, 0:s] * (n / s)
    x, y = x + 0.35 * np.sin(y * 2 * np.pi / 12), y + 0.35 * np.sin(x * 2 * np.pi / 16)
    col, row = np.floor(x).astype(int) % n, np.floor(y).astype(int) % n
    fx, fy = np.mod(x, 1), np.mod(y, 1)
    top = np.clip(np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) / 0.12, 0, 1)
    tone = np.random.default_rng(141).uniform(0.8, 1.1, (n, n))[row, col]
    dark = ((row % 8 == 0) & (col % 8 == 0)) | ((row % 8 == 4) & (col % 8 == 4))
    a = np.where(dark[..., None], rgb('#4c4b4a'), rgb('#cfc6b4')) * (tone * (0.62 + 0.38 * top) * (0.9 + 0.2 * noise(s, 2.2, 142)))[..., None]
    write('Mosaic_Marble', 'BaseColor', a, 'jpg')
    write('Mosaic_Marble', 'Normal', normal_from(top, 0.8), 'jpg')
    write('Mosaic_Marble', 'ORM', np.dstack([0.7 + 0.3 * top, 0.55 - 0.25 * top, 0 * top]), 'jpg')


def embossed_steel():
    """Stainless steel sheets pressed in relief: rows of small pillows 25 cm wide, a joint every metre (2 m of it)."""
    s = 1024
    y, x = np.mgrid[0:s, 0:s] / s
    pillow = np.abs(np.sin(np.pi * 8 * x)) ** 0.5 * np.abs(np.sin(np.pi * 12 * y)) ** 0.5
    joint = np.minimum(np.abs(np.mod(x * 2 + 0.5, 1) - 0.5), np.abs(np.mod(y * 2 + 0.5, 1) - 0.5)) < 0.006
    big = noise(s, 2.4, 131)
    sheet = np.random.default_rng(132).uniform(0.94, 1.04, (2, 2))[(y * 2).astype(int), (x * 2).astype(int)]
    a = rgb('#b9b8b2') * ((0.72 + 0.3 * pillow + 0.08 * big) * sheet * np.where(joint, 0.45, 1))[..., None]
    write('Steel_Embossed', 'BaseColor', a, 'jpg')
    write('Steel_Embossed', 'Normal', normal_from(pillow * np.where(joint, 0.2, 1), 5.0), 'jpg')
    write('Steel_Embossed', 'ORM', np.dstack([0.6 + 0.4 * pillow, 0.34 + 0.14 * big, 0 * big + 0.9]), 'jpg')


# ---- the inside of the Santuario di Santa Rita ----
def veined(name, colour, vein, seed, many=1.0):
    """Polished marble: a colour, and veins of another one."""
    s = 512
    a, b, c = noise(s, 2.5, seed), noise(s, 2.0, seed + 1), noise(s, 2.8, seed + 2)
    v = np.clip((np.exp(-np.abs(a - 0.5) * 34) * 0.7 + np.exp(-np.abs(b - 0.46) * 50) * 0.5) * many * (0.3 + c), 0, 1)[..., None]
    write(name, 'BaseColor', (rgb(colour) * (1 - v) + rgb(vein) * v) * (0.82 + 0.36 * c)[..., None], 'jpg')
    write(name, 'ORM', np.dstack([0 * a + 1, 0.22 + 0.14 * b, 0 * a]), 'jpg')


def gold():
    """Gold ground of the mosaics: small tesserae, each a little brighter or darker."""
    s, n = 512, 64
    y, x = np.mgrid[0:s, 0:s] * (n / s)
    col, row = np.floor(x).astype(int) % n, np.floor(y).astype(int) % n
    fx, fy = np.mod(x, 1), np.mod(y, 1)
    top = np.clip(np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) / 0.14, 0, 1)
    tone = np.random.default_rng(161).uniform(0.7, 1.15, (n, n))[row, col]
    write('Mosaic_Gold', 'BaseColor', rgb('#c39a3c') * (tone * (0.55 + 0.45 * top))[..., None], 'jpg')
    write('Mosaic_Gold', 'Normal', normal_from(top, 0.8), 'jpg')
    write('Mosaic_Gold', 'ORM', np.dstack([0.7 + 0.3 * top, 0.45 - 0.12 * top, 0 * top + 0.35]), 'jpg')


def vault():
    """Painted vaults: warm ochre with small gold stars (the real ones count more than fifteen thousand)."""
    s = 1024
    big = noise(s, 2.4, 171)
    img = Image.fromarray((np.clip(rgb('#8a7650') * (0.8 + 0.4 * big)[..., None], 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for i in range(8):
        for k in range(8):
            cx, cy, r = (i + 0.25 + 0.5 * (k % 2)) * 128, (k + 0.5) * 128, 13
            ring = [(cx + (r if j % 2 == 0 else r * 0.42) * np.sin(j * np.pi / 5), cy - (r if j % 2 == 0 else r * 0.42) * np.cos(j * np.pi / 5)) for j in range(10)]
            d.polygon(ring, fill='#e0bd62')
    write('Vault_Painted', 'BaseColor', img, 'jpg')
    write('Vault_Painted', 'ORM', np.dstack([0 * big + 1, 0.75 + 0.1 * big, 0 * big]), 'jpg')


def stained_glass():
    """Leaded glass: a coloured scene without faces in the middle, pale small panes around, a red and blue border."""
    s = 1024
    rng = np.random.default_rng(181)
    pts = rng.uniform(0, s, (420, 2))
    y, x = np.mgrid[0:s, 0:s]
    d1, d2, who = np.full((s, s), 1e9), np.full((s, s), 1e9), np.zeros((s, s), int)
    for i, (px, py) in enumerate(pts):
        d = np.hypot(x - px, y - py)
        near = d < d1
        d2 = np.where(near, d1, np.minimum(d2, d))
        d1, who = np.where(near, d, d1), np.where(near, i, who)
    pale = [rgb(c) for c in ('#e9e3c4', '#dcd9c2', '#e6cfc4', '#cfdccf', '#efe7d0')]
    deep = [rgb(c) for c in ('#2b4fae', '#b3202c', '#2f8a55', '#e0a63a', '#6b3a8f', '#7fb6d8', '#c9662c')]
    inside = np.hypot((pts[:, 0] - s / 2) / (s * 0.30), (pts[:, 1] - s * 0.55) / (s * 0.34)) < 1
    tone = np.array([(deep if ok else pale)[rng.integers(7 if ok else 5)] for ok in inside]) * rng.uniform(0.75, 1.1, (420, 1))
    a = tone[who]
    edge = np.minimum(np.minimum(x, s - 1 - x), np.minimum(y, s - 1 - y))
    step = ((x + y) // 64) % 2 == 0
    a = np.where((edge < 70)[..., None], np.where(step[..., None], rgb('#a5232c'), rgb('#2a49a0')), a)
    lead = (d2 - d1 < 5) & (edge >= 70) | (np.abs(edge - 70) < 5) | (edge < 8) | ((edge < 70) & ((x + y) % 64 < 6)) | (np.mod(y + 64, 256) < 7)
    a = np.where(lead[..., None], 0.03, a)
    write('Stained_Glass', 'BaseColor', a, 'jpg')
    write('Stained_Glass', 'ORM', np.dstack([0 * d1 + 1, np.where(lead, 0.6, 0.12), 0 * d1]), 'jpg')


def cracked_glass():
    """A car window after a blow, 2 m across: small pale splinters, a web of cracks from the middle."""
    s = 1024
    rng = np.random.default_rng(401)
    y, x = np.mgrid[0:s, 0:s] - s / 2
    far = np.hypot(x, y) / (s / 2)
    img = Image.new('L', (s, s), 0)
    d = ImageDraw.Draw(img)
    spokes = np.sort(rng.uniform(0, 2 * np.pi, 34))
    radii = [0.03, 0.06, 0.1, 0.15, 0.21, 0.29, 0.39, 0.52, 0.7]
    ways = []
    for a in spokes:
        way, turn = [(s / 2, s / 2)], a
        for r in np.linspace(0.04, 1.4, 30):
            turn += rng.normal(0, 0.012)
            way.append((s / 2 + r * s / 2 * np.cos(turn), s / 2 + r * s / 2 * np.sin(turn)))
        ways.append(way)
        d.line(way[:rng.integers(9, 31)], fill=235, width=2)
    for r in radii:
        for a, b in zip(spokes, np.append(spokes[1:], spokes[0] + 2 * np.pi)):
            if rng.random() < 0.8 - 0.45 * r:
                p, q = r * rng.uniform(0.9, 1.1, 2) * s / 2
                d.line([(s / 2 + p * np.cos(a), s / 2 + p * np.sin(a)), (s / 2 + q * np.cos(b), s / 2 + q * np.sin(b))], fill=215, width=2)
    web = np.asarray(img.filter(ImageFilter.GaussianBlur(0.7)), float) / 255
    # splinters: the finest ones round the blow
    pts = np.vstack([rng.normal(0, 0.13, (900, 2)), rng.uniform(-1, 1, (1500, 2))]) * s / 2
    d1, d2, who = np.full((s, s), 1e9), np.full((s, s), 1e9), np.zeros((s, s), int)
    for i, (px, py) in enumerate(pts):
        dd = np.hypot(x - px, y - py)
        near = dd < d1
        d2 = np.where(near, d1, np.minimum(d2, dd))
        d1, who = np.where(near, dd, d1), np.where(near, i, who)
    seam = np.clip(1.6 - (d2 - d1), 0, 1) * np.clip(1.05 - far, 0.12, 1)
    line = np.clip(web + 0.75 * seam, 0, 1)
    pale = np.clip(0.75 - 2.2 * far, 0, 1) * rng.uniform(0.55, 1, len(pts))[who]
    a = rgb('#15191b') * (1 - pale[..., None]) + rgb('#a9b4b4') * pale[..., None]
    a = a * (1 - line[..., None]) + rgb('#dfe8e6') * line[..., None]
    write('Glass_Cracked', 'BaseColor', a, 'jpg')
    write('Glass_Cracked', 'Normal', normal_from(rng.uniform(0, 1, len(pts))[who] * 0.5 + line, 0.5), 'jpg')
    write('Glass_Cracked', 'ORM', np.dstack([0 * far + 1, np.clip(0.08 + 0.6 * line + 0.35 * pale, 0, 1), 0 * far]), 'jpg')


def robed(d, cx, foot, h, robe, cloak, halo='#e2bd5a', arms=0.0):
    """A standing figure in a long robe, without a face, drawn with a few shapes."""
    w = h * 0.17
    d.polygon([(cx - w, foot), (cx + w, foot), (cx + w * 0.62, foot - h * 0.78), (cx - w * 0.62, foot - h * 0.78)], fill=robe)
    d.polygon([(cx - w * 1.15, foot - h * 0.06), (cx - w * 0.35, foot - h * 0.1), (cx - w * 0.2, foot - h * 0.8), (cx - w * 0.8, foot - h * 0.74)], fill=cloak)
    d.polygon([(cx + w * 1.15, foot - h * 0.06), (cx + w * 0.35, foot - h * 0.1), (cx + w * 0.2, foot - h * 0.8), (cx + w * 0.8, foot - h * 0.74)], fill=cloak)
    for k in (-1, 1):
        d.line([(cx + k * w * 0.6, foot - h * 0.72), (cx + k * w * (0.9 + arms), foot - h * (0.55 + 0.28 * arms))], fill=cloak, width=max(2, int(w * 0.35)))
    r = h * 0.075
    d.ellipse([cx - r * 1.75, foot - h * 0.9 - r * 1.75, cx + r * 1.75, foot - h * 0.9 + r * 1.75], fill=halo)
    d.ellipse([cx - r, foot - h * 0.9 - r, cx + r, foot - h * 0.9 + r], fill='#c99a7c')
    d.pieslice([cx - r * 1.2, foot - h * 0.9 - r * 1.3, cx + r * 1.2, foot - h * 0.9 + r * 1.1], 180, 360, fill=cloak)


def tesserae(img, seed, cells=256):
    """The drawing turned into small stones: each takes one colour, with a dark joint."""
    s = img.size[0]
    a = np.asarray(img.convert('RGB').resize((cells, cells), Image.BOX).resize((s, s), Image.NEAREST), float) / 255
    k = s // cells
    tone = np.random.default_rng(seed).uniform(0.86, 1.1, (cells, cells)).repeat(k, 0).repeat(k, 1)
    y, x = np.mgrid[0:s, 0:s] % k
    return a * (tone * np.where((x == 0) | (y == 0), 0.72, 1))[..., None]


def virtues():
    """Four panels of the piers, side by side (1/4 of the width each): the subjects are the real ones, the drawing is new."""
    s = 1024
    img = Image.new('RGB', (s, s), '#1f4434')
    d = ImageDraw.Draw(img)
    looks = (('FIDES', '#5f93b8', '#8fb4c9'), ('SPES', '#3f7f4a', '#a9b86a'), ('CARITAS', '#b0312b', '#c97a2e'), ('SACRIFICIUM', '#a8262e', '#7a4a92'))
    for i, (name, robe, cloak) in enumerate(looks):
        x0, cx = i * 256, i * 256 + 128
        for k in range(-20, 24):  # green lattice
            d.line([(x0 + k * 32, 0), (x0 + k * 32 + s, s)], fill='#7b3a34', width=3)
            d.line([(x0 + k * 32 + s, 0), (x0 + k * 32, s)], fill='#7d8a4a', width=3)
    for i, (name, robe, cloak) in enumerate(looks):
        x0, cx = i * 256, i * 256 + 128
        d.rectangle([x0, 0, x0 + 255, 210], fill='#c39a3c')
        d.ellipse([cx - 44, 60, cx + 44, 148], fill='#c99a7c')
        d.pieslice([cx - 118, 70, cx + 4, 200], 120, 270, fill=cloak)
        d.pieslice([cx - 4, 70, cx + 118, 200], 270, 60, fill=cloak)
        d.rectangle([x0, 206, x0 + 255, 222], fill='#4a3a78')
        for k in range(16):
            u = k * np.pi / 8
            d.line([(cx, 300), (cx + 62 * np.cos(u), 300 + 62 * np.sin(u))], fill='#d9b350', width=9)
        d.ellipse([cx - 36, 264, cx + 36, 336], fill='#d9b350')
        robed(d, cx, 900, 520, robe, cloak, arms=0.7 if i % 2 else 0.1)
        d.rectangle([x0 + 8, 924, x0 + 247, 1000], fill='#c9b27a', outline='#2f5a86', width=8)
        f = font(30)
        d.text((cx - d.textlength(name, font=f) / 2, 944), name, fill='#4a1f1a', font=f)
        d.rectangle([x0, 0, x0 + 255, s - 1], outline='#c39a3c', width=7)
    write('Mosaic_Virtues', 'BaseColor', tesserae(img, 191, 512), 'jpg')
    write('Mosaic_Virtues', 'ORM', np.dstack([np.ones((s, s)), np.full((s, s), 0.4), np.full((s, s), 0.08)]), 'jpg')


def church_paintings():
    """One sheet: left half, the Crucifixion of the apse; right half, Saint Rita, the Sacred Heart, two scenes of the transept."""
    s = 2048
    y, x = np.mgrid[0:s, 0:s] / s
    sky = rgb('#6d5a35') + (rgb('#d2a855') - rgb('#6d5a35')) * np.exp(-((x - 0.25) ** 2 + (y - 0.45) ** 2) * 14)[..., None]
    img = Image.fromarray((np.clip(sky * (0.85 + 0.3 * noise(s, 2.3, 201))[..., None], 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1500, 1023, s], fill='#4d4427')
    for cx, h in ((130, 620), (890, 620), (240, 420), (800, 420)):  # palms
        d.line([(cx, 1560), (cx + 12, 1560 - h)], fill='#4a3a22', width=20)
        for k in range(9):
            u = np.pi * (0.05 + k / 8.9)
            d.line([(cx + 12, 1560 - h), (cx + 12 + 130 * np.cos(u), 1560 - h - 70 * np.sin(u) + 50)], fill='#46522c', width=13)
    d.rectangle([492, 560, 532, 1520], fill='#4a2c1c')
    d.rectangle([300, 700, 724, 742], fill='#4a2c1c')
    d.line([(330, 712), (512, 800), (694, 712)], fill='#d9b08c', width=34)
    d.polygon([(470, 790), (554, 790), (540, 1010), (548, 1300), (476, 1300), (484, 1010)], fill='#d9b08c')
    d.polygon([(470, 990), (554, 990), (560, 1100), (464, 1100)], fill='#e6dfcf')
    d.ellipse([462, 668, 562, 768], fill='#e2bd5a')
    d.ellipse([484, 686, 540, 750], fill='#c99a7c')
    for cx, robe, cloak, h in ((330, '#3c4f7d', '#26345c', 460), (225, '#7a4b3a', '#54362c', 380), (700, '#8a3a34', '#5c6b3c', 460), (805, '#4b4a58', '#7d6a42', 390)):
        robed(d, cx, 1640, h, robe, cloak)
    # Saint Rita, black habit and white veil, with the roses
    d.rectangle([1024, 0, 1535, 1023], fill='#6e6a4e')
    for k in range(70):
        u, v = 1030 + (k * 97) % 500, 40 + (k * 61) % 420
        d.ellipse([u, v, u + 90, v + 60], fill='#8d8659' if k % 2 else '#7c7a5c')
    d.polygon([(1130, 1010), (1430, 1010), (1372, 420), (1200, 420)], fill='#17161a')
    d.polygon([(1185, 640), (1240, 440), (1235, 900)], fill='#232127')
    d.ellipse([1180, 170, 1392, 382], fill='#d8bf6d')
    d.pieslice([1200, 200, 1372, 460], 170, 370, fill='#17161a')
    d.ellipse([1236, 236, 1336, 366], fill='#d2a587')
    d.polygon([(1226, 330), (1346, 330), (1366, 450), (1206, 450)], fill='#ece7da')
    d.line([(1286, 560), (1286, 760)], fill='#8a5a34', width=16)
    d.line([(1236, 620), (1336, 620)], fill='#8a5a34', width=16)
    for k in range(9):
        u, v = 1050 + (k % 3) * 36, 560 + (k // 3) * 60 + 14 * (k % 2)
        d.ellipse([u, v, u + 40, v + 40], fill='#b32536')
    # the Sacred Heart among saints
    d.rectangle([1536, 0, s, 1023], fill='#b88a3a')
    d.ellipse([1640, 60, 1944, 700], fill='#e8c877')
    robed(d, 1792, 820, 640, '#e3dccb', '#b0312b', arms=1.0)
    for cx, robe in ((1590, '#5a4a7a'), (1670, '#3f6f58'), (1914, '#7a3a3a'), (1994, '#39577f')):
        robed(d, cx, 1000, 330, robe, '#6a5a3a')
    # two scenes: the Annunciation, the Visitation
    for x0, sky_, a_, b_ in ((1024, '#5b87b8', ('#e6dfcf', '#d2a05a'), ('#3c5fa8', '#e6dfcf')), (1536, '#7f9fc0', ('#3c5fa8', '#a8b7cf'), ('#b0702e', '#6b7a44'))):
        d.rectangle([x0, 1024, x0 + 511, s], fill=sky_)
        d.rectangle([x0, 1700, x0 + 511, s], fill='#8a7a4c')
        d.polygon([(x0 + 20, 1700), (x0 + 200, 1500), (x0 + 340, 1640), (x0 + 500, 1540), (x0 + 511, 1700)], fill='#6c7f5a')
        robed(d, x0 + 150, 1960, 640, *a_, arms=0.6)
        robed(d, x0 + 370, 1960, 600, *b_, arms=0.2)
        d.rectangle([x0, 1024, x0 + 511, s - 1], outline='#c39a3c', width=26)
    soft = np.asarray(img.filter(ImageFilter.GaussianBlur(1.6)), float) / 255
    write('Church_Paintings', 'BaseColor', soft * (0.88 + 0.24 * noise(s, 1.6, 202))[..., None], 'jpg')
    write('Church_Paintings', 'ORM', np.dstack([np.ones((s, s)), np.full((s, s), 0.6), np.zeros((s, s))]), 'jpg')


def hall_ceiling():
    """The painted ceiling of the hall of Villa Amoretti: four cream lobes full of blue quatrefoils with gold stars, garlands between them,
    a rosette in the middle, gold leaves in the corners (own drawing after photographs)."""
    s = 1024
    img = Image.new('RGB', (s, s), '#b39c92')
    d = ImageDraw.Draw(img)
    c = s / 2

    def turned(pts, q):
        a = q * np.pi / 2
        return [(c + (x - c) * np.cos(a) - (y - c) * np.sin(a), c + (x - c) * np.sin(a) + (y - c) * np.cos(a)) for x, y in pts]
    d.rectangle((0, 0, s, s), outline='#6f5548', width=22)
    for q in range(4):
        d.polygon(turned([(30, 30), (250, 30), (200, 110), (110, 200), (30, 250)], q), fill='#93a5ad')
        for k in range(7):  # gold leaves in the corner
            a = (k + 0.5) / 7 * np.pi / 2
            d.line(turned([(48, 48), (48 + 150 * np.cos(a), 48 + 150 * np.sin(a))], q), fill='#c19a3f', width=13)
    lobe = [(230, 60), (330, 44), (400, 74), (624, 74), (694, 44), (794, 60), (800, 130), (740, 210), (660, 300), (610, 372), (560, 390), (512, 362),
            (464, 390), (414, 372), (364, 300), (284, 210), (224, 130)]
    for q in range(4):
        d.polygon(turned(lobe, q), fill='#8b6f66')
        d.polygon(turned([(c + (x - c) * 0.965, 212 + (y - 212) * 0.95) for x, y in lobe], q), fill='#efe6c4')
    inside = Image.new('L', (s, s), 0)
    e = ImageDraw.Draw(inside)
    for q in range(4):
        e.polygon(turned([(c + (x - c) * 0.84, 205 + (y - 205) * 0.78) for x, y in lobe], q), fill=255)
    for i in range(-1, 24):
        for k in range(-1, 24):
            x, y = (i + 0.5 * (k % 2)) * 46, k * 40
            if 0 < x < s and 0 < y < s and inside.getpixel((int(x), int(y))):
                for dx, dy in ((-7, 0), (7, 0), (0, -6), (0, 6)):
                    d.ellipse((x + dx - 9, y + dy - 8, x + dx + 9, y + dy + 8), fill='#7f97a8')
                for a in range(4):
                    u = a * np.pi / 4
                    d.line((x - 8 * np.cos(u), y - 8 * np.sin(u), x + 8 * np.cos(u), y + 8 * np.sin(u)), fill='#d9b24c', width=3)
    for q in range(4):  # garlands of leaves and flowers along the diagonals
        for k in range(46):
            t = k / 45
            x, y = 200 + 200 * t, 200 + 200 * t + 26 * np.sin(t * 9)
            for (px, py), col in zip(turned([(x, y), (x + 9, y - 7)], q), ('#55663f', ('#a8453a', '#d9b24c', '#55663f')[k % 3])):
                d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=col)
    for r, col in ((128, '#8b6f66'), (120, '#d8bfb4'), (84, '#efe6c4'), (30, '#d9b24c')):
        d.ellipse((c - r, c - r, c + r, c + r), fill=col)
    for k in range(16):
        a = k * np.pi / 8
        r = 76 if k % 2 == 0 else 50
        d.polygon([(c + r * np.cos(a), c + r * np.sin(a)), (c + 26 * np.cos(a + 0.3), c + 26 * np.sin(a + 0.3)), (c + 26 * np.cos(a - 0.3), c + 26 * np.sin(a - 0.3))], fill='#c19a3f')
        d.ellipse((c + 102 * np.cos(a) - 8, c + 102 * np.sin(a) - 8, c + 102 * np.cos(a) + 8, c + 102 * np.sin(a) + 8), fill='#d9b24c')
    old = np.asarray(img.filter(ImageFilter.GaussianBlur(0.8)), dtype=float) / 255 * (0.86 + 0.24 * noise(s, 1.8, 211))[..., None]
    write('Hall_Ceiling', 'BaseColor', old, 'jpg')
    write('Hall_Ceiling', 'ORM', np.dstack([np.ones((s, s)), np.full((s, s), 0.8), np.zeros((s, s))]), 'jpg')


def hall_wall():
    """One bay of the painted walls of the same hall: brown architecture, green fluted columns with gold capitals, a niche with a shell,
    a medallion, the dark cornice, the row of the upper windows left empty (own drawing after photographs)."""
    s = 1024
    img = Image.new('RGB', (s, s), '#94785f')
    d = ImageDraw.Draw(img)
    d.rectangle((0, 900, s, s), fill='#6d5443')
    for x in (0, 512):
        d.rectangle((x + 40, 925, x + 472, 1000), outline='#b39a7c', width=8)
    d.rectangle((0, 890, s, 904), fill='#c2aa88')
    d.rectangle((300, 420, 724, 880), fill='#7d634e', outline='#c2aa88', width=10)  # niche
    d.pieslice((300, 250, 724, 640), 180, 360, fill='#7d634e', outline='#c2aa88', width=10)
    d.rectangle((310, 440, 714, 870), fill='#87705a')
    for k in range(9):  # the shell
        a = np.pi * (k + 0.5) / 9
        d.line((512, 440, 512 - 178 * np.cos(a), 440 - 160 * np.sin(a)), fill='#c9ae7d' if k % 2 else '#a98c63', width=30)
    d.ellipse((480, 405, 544, 465), fill='#d8b968')
    d.ellipse((420, 540, 604, 780), fill='#594437', outline='#d0b06a', width=14)
    d.ellipse((470, 585, 554, 690), fill='#cbb794')
    d.polygon([(445, 765), (480, 690), (545, 690), (580, 765)], fill='#cbb794')
    for x in (70, 834):  # fluted columns
        d.rectangle((x, 400, x + 120, 880), fill='#5d7763')
        for k in range(6):
            d.rectangle((x + 8 + 19 * k, 400, x + 15 + 19 * k, 872), fill='#87a08a' if k < 3 else '#425a49')
        d.rectangle((x - 14, 866, x + 134, 892), fill='#c2aa88')
        d.polygon([(x - 22, 300), (x + 142, 300), (x + 118, 402), (x + 2, 402)], fill='#b9923f')
        for k in range(5):
            d.ellipse((x - 12 + 30 * k, 316, x + 12 + 30 * k, 390), fill='#d8b968', outline='#7d5f2a', width=3)
    d.rectangle((0, 236, s, 296), fill='#5a463a')
    d.rectangle((0, 226, s, 240), fill='#c2aa88')
    for k in range(32):
        d.rectangle((k * 32 + 4, 208, k * 32 + 22, 226), fill='#c2aa88')
    d.rectangle((0, 0, s, 200), fill='#8a705b')
    d.rectangle((0, 0, s, 14), fill='#c2aa88')
    for x in (60, 900):
        d.rectangle((x, 26, x + 64, 190), fill='#6b5344', outline='#b39a7c', width=5)
        d.ellipse((x + 12, 60, x + 52, 120), fill='#c49b45')
    old = np.asarray(img.filter(ImageFilter.GaussianBlur(1.2)), dtype=float) / 255 * (0.84 + 0.28 * noise(s, 1.7, 212))[..., None]
    write('Hall_Wall', 'BaseColor', old, 'jpg')
    write('Hall_Wall', 'ORM', np.dstack([np.ones((s, s)), np.full((s, s), 0.8), np.zeros((s, s))]), 'jpg')


GOODS = (  # rows of the atlas of Shop_Goods, from the bottom: words of its eight packages, colours; every name is a plain noun
    (('PASTA', 'RISO', 'FARINA', 'BISCOTTI', 'CEREALI', 'ZUCCHERO', 'SALE', 'CRACKER'), ('#1f4f9c', '#c9a227', '#e9e2cf', '#b5522c', '#d9822b', '#e7e7e7', '#2f7fc4', '#a3211f')),
    (('TONNO', 'PELATI', 'CECI', 'PISELLI', 'FAGIOLI', 'MAIS', 'OLIVE', 'SUGO'), ('#21618c', '#b03a2e', '#c8963e', '#4d8f3a', '#7b3f2a', '#e0b72c', '#5d6d2e', '#a93226')),
    (('LATTE', 'SUCCO', 'YOGURT', 'PANNA', 'BURRO', 'FORMAGGIO', 'UOVA', 'TE'), ('#f0f3f6', '#e98b1c', '#e6a8bd', '#dfe9f2', '#f2dd8c', '#f0c94a', '#d9c3a0', '#b9772e')),
    (('ACQUA', 'VINO', 'BIRRA', 'OLIO', 'ARANCIATA', 'ACETO', 'COLA', 'SPUMANTE'), ('#8fc3dd', '#4a1420', '#a8641b', '#9aa02c', '#e97818', '#6b3a1e', '#2b1510', '#3f5a34')),
    (('PATATINE', 'CARAMELLE', 'CIOCCOLATO', 'POPCORN', 'GRISSINI', 'NOCI', 'TARALLI', 'MERENDE'), ('#d8b41f', '#c43c7a', '#4b2a1c', '#cf3d2e', '#caa25c', '#8a6238', '#d7b98a', '#5b8fc7')),
    (('DETERSIVO', 'SAPONE', 'SHAMPOO', 'CARTA', 'SPUGNE', 'CANDEGGINA', 'BUCATO', 'PIATTI'), ('#2a5fb0', '#69b38a', '#8a4fa3', '#eef0ee', '#e5c22d', '#e9f0f5', '#cc4a2f', '#3aa35a')),
    (('SCIROPPO', 'CEROTTI', 'GARZE', 'VITAMINE', 'CREMA', 'COLLIRIO', 'TISANA', 'TERMOMETRO'), ('#eef3f1', '#d9ece2', '#e9eef5', '#f3e3c0', '#f2dfe6', '#dbe9f4', '#cfe0bd', '#f3f3ee')),
    (('ROMANZI', 'GIALLI', 'STORIA', 'VIAGGI', 'CUCINA', 'POESIA', 'ARTE', 'FIABE'), ('#7a2e2e', '#d8b022', '#4b5a3a', '#2f6f86', '#b5653a', '#6a5480', '#30343c', '#c05a86')),
)


def shop_goods():
    """Fronts of 64 invented packages, 8 x 8 on one metre: plain names of things, no brands."""
    s, c = 2048, 256
    img = Image.new('RGB', (s, s), '#777777')
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(77)
    for r, (words, colours) in enumerate(GOODS):
        for k, (word, colour) in enumerate(zip(words, colours)):
            x, y = k * c, s - (r + 1) * c
            light = rgb(colour).mean() > 0.6
            ink, second = ('#23303a', '#b9322b') if light else ('#ffffff', '#f3d24a')
            d.rectangle([x, y, x + c, y + c], fill=colour)
            if r == 7:  # spines of books, six in a cell
                for b in range(6):
                    tone = tuple(int(255 * min(1, max(0, v * q))) for v, q in zip(rgb(colours[(k + b * 3) % 8]), rng.uniform(0.7, 1.25, 3)))
                    d.rectangle([x + b * 43, y + int(rng.integers(0, 40)), x + b * 43 + 40, y + c], fill=tone)
                    d.rectangle([x + b * 43 + 10, y + 70, x + b * 43 + 30, y + 190], fill=ink if b % 2 else second)
                continue
            shape = (k + r) % 4
            if shape == 0:
                d.ellipse([x + 28, y + 96, x + 228, y + 236], fill=second)
                d.ellipse([x + 60, y + 116, x + 196, y + 216], fill=colour)
            elif shape == 1:
                d.rectangle([x, y + 130, x + c, y + 200], fill=second)
            elif shape == 2:
                d.polygon([(x, y + 250), (x + c, y + 120), (x + c, y + 256), (x, y + 256)], fill=second)
            else:
                for q in range(4):
                    d.ellipse([x + 18 + q * 56, y + 150, x + 66 + q * 56, y + 200], fill=second)
            size = 50
            while d.textlength(word, font=font(size)) > c - 28:
                size -= 2
            d.text((x + c / 2, y + 58), word, font=font(size), fill=ink, anchor='mm')
            for q in range(3):  # small print
                d.rectangle([x + 30, y + 224 + q * 9, x + 30 + int(rng.integers(60, 180)), y + 227 + q * 9], fill=ink)
    a = np.asarray(img, float) / 255
    flat = np.full((512, 512), 0.5)
    write('Shop_Goods', 'BaseColor', a, 'jpg')
    write('Shop_Goods', 'Normal', normal_from(flat, 1.0), 'jpg')
    write('Shop_Goods', 'ORM', np.dstack([flat * 0 + 1, flat * 0 + 0.42, flat * 0]), 'jpg')


def shop_tiles(name, colour, joint, n, seed):
    """Square floor tiles, n to the metre."""
    s = 1024
    yy, xx = np.mgrid[0:s, 0:s] / s * n
    edge = np.minimum(np.minimum(xx % 1, 1 - xx % 1), np.minimum(yy % 1, 1 - yy % 1)) / n
    line = np.clip(1 - edge / 0.004, 0, 1)
    rng = np.random.default_rng(seed)
    tone = 0.93 + 0.1 * rng.random((n, n))[yy.astype(int) % n, xx.astype(int) % n] + 0.08 * (noise(s, 1.6, seed) - 0.5)
    c = rgb(colour) * tone[..., None] * (1 - line[..., None]) + rgb(joint) * line[..., None]
    write(name, 'BaseColor', c, 'jpg')
    write(name, 'Normal', normal_from(-line, 1.0), 'jpg')
    write(name, 'ORM', np.dstack([1 - 0.3 * line, 0.28 + 0.4 * line + 0.1 * noise(s, 1.2, seed + 1), 0 * line]), 'jpg')


def paving():
    """Interlocking concrete blocks, 20 x 10 cm in staggered rows, grey-brown and worn (paths of the gardens)."""
    s, metres = 1024, 2.0
    y, x = np.mgrid[0:s, 0:s] * (metres / s)
    row = np.floor(y / 0.1).astype(int)
    u = np.mod(x + 0.1 * (row % 2) + 0.012 * np.sin(y * 2 * np.pi / 0.1), metres)  # the wavy side of the blocks
    col = np.floor(u / 0.2).astype(int)
    gap = np.minimum(np.minimum(np.mod(u, 0.2), 0.2 - np.mod(u, 0.2)), np.minimum(np.mod(y, 0.1), 0.1 - np.mod(y, 0.1)))
    top = np.clip(gap / 0.008, 0, 1)
    tone = np.random.default_rng(21).uniform(0.86, 1.12, (20, 10))[row % 20, col % 10]
    big, fine = noise(s, 2.2, 22), noise(s, 0.5, 23)
    a = rgb('#8f8376') * (tone * (0.72 + 0.3 * big + 0.25 * fine) * (0.5 + 0.5 * top))[..., None]
    write('Paving_Blocks', 'BaseColor', a, 'jpg')
    write('Paving_Blocks', 'Normal', normal_from(top * 2.2 + fine * 0.5, 1.0), 'jpg')
    write('Paving_Blocks', 'ORM', np.dstack([0.6 + 0.4 * top, np.clip(0.8 + 0.2 * fine, 0, 1), 0 * top]), 'jpg')


def ground():
    """Bare earth under the plane trees: thin dry grass, pebbles and some fallen leaves."""
    s, metres = 1024, 3.0
    rng = np.random.default_rng(31)
    big, mid, fine = noise(s, 2.4, 32), noise(s, 1.3, 33), noise(s, 0.2, 34)
    grass = np.clip((big - 0.5) * 4 + 0.35 + (fine - 0.5) * 1.5, 0, 1)[..., None]
    a = (rgb('#8d7657') * (1 - grass) + rgb('#77784a') * grass) * (0.62 + 0.45 * mid + 0.3 * fine)[..., None]
    height = mid * 1.5 + fine * 0.8
    shape = leaf_outline('platanus')
    yy, xx = np.mgrid[0:s, 0:s]
    for _ in range(70):
        cx, cy, size, turn = rng.uniform(0, s), rng.uniform(0, s), rng.uniform(0.11, 0.2) * s / metres, rng.uniform(0, 2 * np.pi)
        dx, dy = np.mod(xx - cx + s / 2, s) - s / 2, np.mod(yy - cy + s / 2, s) - s / 2
        t = np.mod(np.arctan2(dx, -dy) + turn, 2 * np.pi)
        r = np.hypot(shape[:, 0], shape[:, 1])
        k = np.hypot(dx, dy) < size * np.interp(t, np.linspace(0, 2 * np.pi, len(r) + 1), np.append(r, r[0]))
        colour = rgb(['#9a6a38', '#7d5430', '#b08a4c'][int(rng.integers(3))]) * rng.uniform(0.8, 1.15)
        a[k] = (colour * (0.8 + 0.4 * mid[..., None]))[k]
        height[k] = 2.6 + 0.4 * mid[k]
    write('Ground_Planes', 'BaseColor', a, 'jpg')
    write('Ground_Planes', 'Normal', normal_from(height, 1.0), 'jpg')
    write('Ground_Planes', 'ORM', np.dstack([0.75 + 0.25 * mid, 0.88 + 0.1 * fine, 0 * mid]), 'jpg')


def marble():
    """White marble with soft grey veins (name plates of the gardens)."""
    s = 512
    a, b = noise(s, 2.6, 41), noise(s, 2.0, 42)
    vein = np.exp(-np.abs(a - 0.5) * 38) * 0.6 + np.exp(-np.abs(b - 0.47) * 60) * 0.4
    write('Marble_White', 'BaseColor', rgb('#e3e3e1') * (1 - 0.34 * vein * (0.4 + b) - 0.05 * a)[..., None], 'jpg')
    write('Marble_White', 'ORM', np.dstack([0 * a + 1, 0.35 + 0.15 * b, 0 * a]), 'jpg')


SPECIAL = {
    'Paving_Blocks': (paving, 2.0),
    'Ground_Planes': (ground, 3.0),
    'Marble_White': (marble, 1.0),
    'Shop_Goods': (shop_goods, 1.0),
    'Shop_Tiles_Light': (lambda: shop_tiles('Shop_Tiles_Light', '#d5d0c4', '#8f8a80', 2, 301), 1.0),
    'Shop_Tiles_Dark': (lambda: shop_tiles('Shop_Tiles_Dark', '#6b5f55', '#3b352f', 3, 302), 1.0),
    'Hall_Ceiling': (hall_ceiling, 1.0),
    'Hall_Wall': (hall_wall, 1.0),
    'Marble_Green': (lambda: veined('Marble_Green', '#1f2f29', '#8ea096', 151, 0.8), 1.5),
    'Marble_Cipollino': (lambda: veined('Marble_Cipollino', '#83918a', '#b9c2b8', 152), 1.8),
    'Marble_Rose': (lambda: veined('Marble_Rose', '#c79b80', '#e6d2bf', 153), 1.2),
    'Marble_Cream': (lambda: veined('Marble_Cream', '#d8c7a8', '#b59a74', 154, 0.6), 1.5),
    'Mosaic_Gold': (gold, 1.0),
    'Vault_Painted': (vault, 2.4),
    'Stained_Glass': (stained_glass, 1.0),
    'Glass_Cracked': (cracked_glass, 2.0),
    'Marble_Brown': (lambda: veined('Marble_Brown', '#4a2b24', '#8a6a5c', 158, 0.25), 1.5),
    'Glass_Yellow': (lambda: panes('Glass_Yellow', '#f0a417', 211), 1.5),
    'Concrete_Fair': (lambda: fair_concrete(), 3.0),
    'Roof_Copper': (lambda: copper_roof(), 2.0),
    'Tiles_White': (lambda: tiles('Tiles_White', '#e6e6e0', '#a9aaa5', 12, 6, 241), 1.2),
    'Tiles_Cream': (lambda: tiles('Tiles_Cream', '#dcbf8a', '#9d8a66', 6, 12, 251), 1.4),
    'Tiles_Navy': (lambda: tiles('Tiles_Navy', '#2b2e55', '#8a8a92', 8, 8, 281, 0.15), 1.2),
    'Tiles_Blue': (lambda: tiles('Tiles_Blue', '#8fc3e2', '#5b6f7e', 5, 5, 291, 0.15), 1.2),
    'Tiles_Beige': (lambda: tiles('Tiles_Beige', '#d5c9b4', '#94897a', 4, 4, 301, 0.4), 1.6),
    'Floor_Beech': (lambda: glulam('Floor_Beech', '#c99a63', 14, 311), 1.0),
    'Tiles_Grey': (lambda: tiles('Tiles_Grey', '#a9a8a0', '#74736d', 10, 10, 261, 0.55), 1.5),
    'Wood_Glulam': (lambda: glulam('Wood_Glulam', '#b06a34', 24, 271), 1.0),
    'Mosaic_Virtues': (virtues, 1.0),
    'Church_Paintings': (church_paintings, 1.0),
    'Mosaic_Marble': (mosaic, 2.0),
    'Stone_Rubble': (rubble, 3.0),
    'Brick_Rose': (lambda: brick_toned('Brick_Rose', '#a87868'), 3.0),
    'Brick_Brown': (lambda: brick_toned('Brick_Brown', '#865a48'), 3.0),
    'Brick_Sand': (lambda: brick_toned('Brick_Sand', '#ba997f'), 3.0),
    'Steel_Embossed': (embossed_steel, 2.0),
    'Clay_Court': (clay, 4.0),
    'Turf_Sport': (turf, 2.0),
    'Turf_Mown_Light': (lambda: turf('Turf_Mown_Light', '#5a8f3a'), 2.0),
    'Turf_Mown_Dark': (lambda: turf('Turf_Mown_Dark', '#437a30'), 2.0),
    'Water_Pool': (lambda: water('Water_Pool', '#45b6cf', 111), 5.0),
    'Water_Deep': (lambda: water('Water_Deep', '#1b84b4', 121), 5.0),
    'Water_Pond': (lambda: water('Water_Pond', '#2c4f43', 133), 5.0),
    'Polycarbonate': (polycarbonate, 1.0),
    'Chain_Link': (chain_link, 0.42),
    'Leaves_Fagus': (beech, 1.0),
    'Paving_Blocks': (paving, 2.0),
    'Ground_Planes': (ground, 3.0),
    'Marble_White': (marble, 1.0),
    'Travertine': (travertine, 1.2),
    'Leaves_Cedrus': (cedar, 1.0),
    'Clock_Face': (clock, 2.7),
    'Facade_Trim': (trim, 2.0),
    'Leaves_Tilia': (lambda: leaves('Leaves_Tilia', 'tilia', '#4d7030', 300, 5), 1.0),
    'Leaves_Platanus': (lambda: leaves('Leaves_Platanus', 'platanus', '#64813a', 210, 8), 1.0),
    'Leaves_Celtis': (lambda: leaves('Leaves_Celtis', 'celtis', '#55732f', 330, 21), 1.0),
    'Leaves_Acer': (lambda: leaves('Leaves_Acer', 'acer', '#4f7a2c', 210, 22), 1.0),
    'Leaves_Acer_Red': (lambda: leaves('Leaves_Acer_Red', 'acer', '#4a2329', 210, 23), 1.0),
    'Leaves_Aesculus': (lambda: leaves('Leaves_Aesculus', 'aesculus', '#45692a', 130, 24), 1.0),
    'Leaves_Quercus': (lambda: leaves('Leaves_Quercus', 'quercus', '#4b6a2e', 300, 25), 1.0),
    'Leaves_Prunus': (lambda: leaves('Leaves_Prunus', 'prunus', '#57262f', 330, 26), 1.0),
    'Leaves_Salix': (lambda: leaves('Leaves_Salix', 'salix', '#76875a', 420, 27), 1.0),
    'Bark_Celtis': (lambda: bark('Bark_Celtis', '#8b8983', 31), 1.0),
    'Bark_Prunus': (lambda: bark('Bark_Prunus', '#5b4038', 34), 1.0),
    'Stop_Sign': (lambda: sign('Stop_Sign'), 1.2),
}

MASKED = ('Polycarbonate', 'Chain_Link', 'Room_Plant_Leaves')  # besides the leaves: drawn two-sided, light goes through


def table():
    sets = {}
    for n, (asset, metres, *_rest) in PHOTO.items():
        sets[n] = dict(tile_metres=metres, source='Poly Haven, {} (CC0)'.format(asset))
    for n, (asset, *_rest) in MODEL.items():
        sets[n] = dict(tile_metres=1.0, source='Poly Haven, {} (CC0)'.format(asset))
    for n in PAINT:
        sets[n] = dict(tile_metres=1.0, source='generated by art/tools/build_textures.py')
    for n, (_f, metres) in SPECIAL.items():
        sets[n] = dict(tile_metres=metres, source='generated by art/tools/build_textures.py')
        if n == 'Stone_Rubble':
            sets[n]['source'] = 'Poly Haven, rough_block_wall (CC0), toned'
        if n in ('Brick_Rose', 'Brick_Brown', 'Brick_Sand'):
            sets[n]['source'] = 'Poly Haven, brick_wall_006 (CC0), toned'
        if n.startswith('Leaves_') or n in MASKED:
            sets[n]['masked'] = True
    text = {'comment': 'Written by art/tools/build_textures.py. UVs are in metres: tile_metres is how much a texture '
                       'covers; masked: alpha of BaseColor cuts the shape (two-sided foliage).', 'sets': sets}
    (ROOT / 'art' / 'materials.json').write_text(json.dumps(text, indent=2) + '\n', encoding='utf-8')


def main():
    wanted = sys.argv[1:]
    table()
    for n in PHOTO:
        if not wanted or n in wanted:
            photo(n)
    for n in MODEL:
        if not wanted or n in wanted:
            model(n)
    for n in PAINT:
        if not wanted or n in wanted:
            paint(n)
    for n, (f, _m) in SPECIAL.items():
        if not wanted or n in wanted:
            f()


if __name__ == '__main__':
    main()
