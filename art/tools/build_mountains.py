"""The horizon of Turin: the Alps from the Maritime Alps to Monte Rosa and the hills east of the Po, as seen from Santa Rita.

    blender --background --python art/tools/build_mountains.py            (`-- none`: only the file)

A ring 9 km away that City/CityWeather keeps around the camera: each summit is drawn at its real bearing and at the real angle over
the horizon, from its position and height, the 245 m of Santa Rita and the roundness of the earth (with the usual refraction).
Frame: x east, y north, z 0 = the eye. Texture coordinates: u = bearing, v = real height in units of 5,000 m (the material M_CityMountains
draws the snow above the snow line of the day from it).

Real data: position and height of the summits (public figures, rounded).
Invented details: everything between one summit and the next, the crests, the rocks.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_art as nt  # noqa: E402
from nt_art import Asset  # noqa: E402

EYE = (45.043, 7.645, 245.0)
RING = 9000.0
# latitude, longitude, height, metres lost for each km aside
ALPS = [
    (44.178, 7.305, 3297, 90), (44.178, 7.686, 2651, 70), (44.17, 7.79, 2630, 70), (44.29, 7.60, 2231, 80), (44.42, 6.93, 3000, 70),
    (44.6675, 7.0906, 3841, 150), (44.70, 7.05, 3171, 90), (44.77, 7.00, 3000, 80), (44.87, 7.06, 2870, 80), (44.96, 7.06, 2820, 80), (45.062, 7.109, 2890, 90),
    (45.10, 6.95, 2700, 70), (45.2036, 7.0772, 3538, 130), (45.30, 7.12, 3604, 110), (45.3286, 7.1453, 3676, 110), (45.412, 7.179, 3619, 110),
    (45.5178, 7.2661, 4061, 110), (45.52, 7.40, 3400, 90), (45.55, 7.55, 2900, 70), (45.60, 7.74, 2600, 70), (45.567, 7.867, 2371, 80),
    (45.9764, 7.6586, 4478, 160), (45.9225, 7.8353, 4527, 90), (45.9369, 7.8669, 4634, 90), (45.62, 7.94, 2335, 60)]
FOOTHILLS = [(44.80, 7.28, 1300, 60), (44.90, 7.27, 1500, 60), (44.97, 7.30, 1445, 70), (45.03, 7.32, 1400, 60), (45.098, 7.343, 962, 90), (45.1147, 7.4556, 1150, 130),
             (45.17, 7.37, 2302, 110), (45.24, 7.42, 1700, 70), (45.33, 7.48, 1700, 60), (45.40, 7.62, 1500, 60)]
HILLS = [(45.0808, 7.7675, 672, 60), (45.06, 7.76, 600, 50), (45.0297, 7.7333, 715, 55), (45.00, 7.74, 560, 45), (44.97, 7.76, 480, 40), (45.11, 7.80, 600, 45), (45.13, 7.86, 560, 40)]


def seen(lat, lon):
    n = (lat - EYE[0]) * 111.2
    e = (lon - EYE[1]) * 111.32 * math.cos(math.radians(EYE[0]))
    return math.degrees(math.atan2(e, n)) % 360, math.hypot(e, n)  # bearing, km


def noise(rnd_seed, x):
    """Smooth random line, period 1 in x."""
    k = math.floor(x)

    def r(i):
        return random.Random(rnd_seed * 7919 + i).random()
    t = x - k
    t = t * t * (3 - 2 * t)
    return r(k) * (1 - t) + r(k + 1) * t


def layer(a, peaks, seed, rough, step, ring):
    rows = [(seen(p[0], p[1]), p[2], p[3]) for p in peaks]
    cols, n = [], round(360 / step)
    for i in range(n + 1):
        b = i * step
        best = (0.0, 40.0)
        for (at, far), high, fall in rows:
            off = abs((b - at + 180) % 360 - 180)
            aside = math.radians(off) * far  # km
            top = high - fall * aside
            if off < 40 and top / far > best[0] / best[1]:
                best = (top, far)
        top, far = best
        jag = sum((0.5 - abs(2 * noise(seed + o, b * f) - 1)) * w for o, (f, w) in enumerate(((0.30, 0.9), (0.8, 0.6), (2.0, 0.4))))  # pointed
        top = top - rough * (0.95 - jag) * 0.6 if top > EYE[2] + 60 else 0.0
        cols.append((b, top, far))
    parts = 4
    grid = []
    for j in range(parts + 1):
        row = []
        for i, (b, top, far) in enumerate(cols):
            q = j / parts
            high = EYE[2] + (max(top, EYE[2] - 60) - EYE[2]) * q if top else EYE[2] - 60
            drop = 0.87 * far * far / (2 * 6371) * 1000
            z = (high - EYE[2] - drop * q) / (far * 1000) * ring
            r = ring + 200 * (noise(seed + 9, b * 0.15 + q) - 0.5) + 300 * q  # almost smooth: the material draws the ridges
            t = math.radians(b)
            row.append(((r * math.sin(t), r * math.cos(t), z - (700 if j == 0 else 0)), (b / 30.0, high / 5000.0)))
        grid.append(row)
    a.grid([[p[0] for p in row] for row in grid], 'M_Stone_Light', uvs=[[p[1] for p in row] for row in grid])


def main():
    nt.reset()
    a = Asset('SM_Life_Mountains', 'Life', 40000, collision=False)
    layer(a, ALPS, 1, 1000, 0.2, RING)
    layer(a, FOOTHILLS, 40, 420, 0.3, RING * 0.93)
    layer(a, HILLS, 80, 60, 0.6, RING * 0.88)
    a.export()
    nt.save('Mountains')
    nt.write_qa('A6_Mountains', [a])


if __name__ == '__main__':
    main()
