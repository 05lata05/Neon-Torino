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

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / 'art' / 'textures'
UA = {'User-Agent': 'neon-torino-art/1.0'}

# set: (Poly Haven id, metres covered, target colour '#rrggbb' or None, strength of the toning, contrast, size)
PHOTO = {
    'Plaster_Ochre': ('painted_plaster_wall', 2.0, '#d9a66e', 1.0, 0.9, 1024),
    'Plaster_Yellow': ('painted_plaster_wall', 2.0, '#e8cf8e', 1.0, 0.9, 1024),
    'Plaster_Cream': ('painted_plaster_wall', 2.0, '#e8dabf', 1.0, 0.9, 1024),
    'Plaster_Grey': ('painted_plaster_wall', 2.0, '#bdb8ae', 1.0, 0.9, 1024),
    'Plaster_White': ('painted_plaster_wall', 2.0, '#e6e3dc', 1.0, 0.9, 1024),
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
    'Wood_Bench': ('wood_planks', 1.5, '#7a5233', 0.6, 0.9, 1024),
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
    'Windscreen_Green': ('#1f5b40', 0.9, 0.0, 0.3, 0.6),
    'Paint_Sky': ('#8fd0dc', 0.4, 0.0, 0.12, 0.08),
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


def paint(name):
    colour, rough, metal, dirt, bump = PAINT[name]
    s = 256
    big, fine = noise(s, 2.2, sum(map(ord, name))), noise(s, 0.6, 7)
    a = rgb(colour) * (1 - dirt * (0.55 * big[..., None] + 0.25 * fine[..., None]) + dirt * 0.4)
    write(name, 'BaseColor', a, 'png')
    write(name, 'Normal', normal_from(fine, bump), 'png')
    write(name, 'ORM', np.dstack([np.ones((s, s)), np.clip(rough + (big - 0.5) * dirt, 0.03, 1), np.full((s, s), metal)]), 'png')


# ---- the facade trim sheet ----
# 2 m x 2 m at 1024 px. Strips (v in metres from the bottom), all of them tile along u.
TRIM = {
    'glass': (0.00, 0.40), 'shutter': (0.40, 0.90), 'frame': (0.90, 1.00), 'railing': (1.00, 1.10),
    'slab': (1.10, 1.35), 'stone': (1.35, 1.65), 'door': (1.65, 1.85), 'dark': (1.85, 2.00),
}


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


LEAF_SIZE = {'tilia': 1.0, 'celtis': 1.15, 'prunus': 0.95, 'quercus': 1.25, 'aesculus': 2.0, 'acer': 1.35}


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


def turf():
    """Artificial grass: short upright blades with sand between them."""
    s = 1024
    rng = np.random.default_rng(81)
    fx, fy = np.meshgrid(np.fft.fftfreq(s) * s, np.fft.fftfreq(s) * s)
    f = np.hypot(fx, fy * 5)
    f[0, 0] = 1
    blades = np.fft.ifft2(np.fft.fft2(rng.normal(size=(s, s))) / f ** 0.35).real
    blades = np.clip(blades / (blades.std() * 5) + 0.5, 0, 1)
    big = noise(s, 2.4, 82)
    a = rgb('#3a6e3c') * (0.55 + 0.7 * blades + 0.2 * big)[..., None]
    write('Turf_Sport', 'BaseColor', a, 'jpg')
    write('Turf_Sport', 'Normal', normal_from(blades, 1.6), 'jpg')
    write('Turf_Sport', 'ORM', np.dstack([0.6 + 0.4 * blades, 0.9 + 0 * big, 0 * big]), 'jpg')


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


SPECIAL = {
    'Mosaic_Marble': (mosaic, 2.0),
    'Stone_Rubble': (rubble, 3.0),
    'Steel_Embossed': (embossed_steel, 2.0),
    'Clay_Court': (clay, 4.0),
    'Turf_Sport': (turf, 2.0),
    'Water_Pool': (lambda: water('Water_Pool', '#45b6cf', 111), 5.0),
    'Water_Deep': (lambda: water('Water_Deep', '#1b84b4', 121), 5.0),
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
    'Bark_Celtis': (lambda: bark('Bark_Celtis', '#8b8983', 31), 1.0),
    'Bark_Prunus': (lambda: bark('Bark_Prunus', '#5b4038', 34), 1.0),
    'Stop_Sign': (lambda: sign('Stop_Sign'), 1.2),
}

MASKED = ('Polycarbonate', 'Chain_Link')  # besides the leaves: drawn two-sided, light goes through


def table():
    sets = {}
    for n, (asset, metres, *_rest) in PHOTO.items():
        sets[n] = dict(tile_metres=metres, source='Poly Haven, {} (CC0)'.format(asset))
    for n in PAINT:
        sets[n] = dict(tile_metres=1.0, source='generated by art/tools/build_textures.py')
    for n, (_f, metres) in SPECIAL.items():
        sets[n] = dict(tile_metres=metres, source='generated by art/tools/build_textures.py')
        if n == 'Stone_Rubble':
            sets[n]['source'] = 'Poly Haven, rough_block_wall (CC0), toned'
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
    for n in PAINT:
        if not wanted or n in wanted:
            paint(n)
    for n, (f, _m) in SPECIAL.items():
        if not wanted or n in wanted:
            f()


if __name__ == '__main__':
    main()
