// The city for the Unreal tools: data/torino.json plus the strips up to the real borders of Santa Rita (data/zones/santa_rita/strips.json,
// tools/zone_strips.py). The strips come last in every list, so what was there keeps its number and its look.
import fs from 'node:fs';
import path from 'node:path';

const read = (root, file) => JSON.parse(fs.readFileSync(path.join(root, 'data', file), 'utf8'));

export function loadCity(root) {
  const data = read(root, 'torino.json'),
    zone = read(root, 'zones/santa_rita/zone.json'),
    ids = read(root, 'zones/santa_rita/ids.json');
  data.origin0 = zone.origin;
  data.places = read(root, 'zones/santa_rita/gameplay.json');
  delete data.places.comment;
  data.ids = ids; // OSM ids of R, B and A
  data.levels = read(root, 'zones/santa_rita/corrections.json').levels;
  data.joints = [];
  data.signs = read(root, 'santa_rita_shop_signs.json');
  if (!zone.strips) return data; // not built yet
  const more = read(root, 'zones/santa_rita/strips.json');
  const first = data.names.length;
  data.names.push(...more.names);
  data.R.push(...more.R.map(r => [r[0], r[1], r[2] < 0 ? r[2] : r[2] + first, ...r.slice(3)]));
  for (const k of ['B', 'BR', 'A', 'TS', 'BS']) data[k].push(...more[k]);
  data.BF += more.BF;
  for (const [k, rows] of Object.entries(more.SF)) data.SF[k].push(...rows);
  data.joints = more.joints;
  data.signs.push(...more.signs);
  for (const k of ['R', 'B', 'A']) ids[k].push(...more.ids[k]);
  return data;
}

// numbers from 0 to 1 that depend only on a name (an OSM id and what they are for), never on what else is in the city
export function randomOf(name) {
  let h = 2166136261;
  for (let i = 0; i < name.length; i++) h = Math.imul(h ^ name.charCodeAt(i), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// a road that was there gets the points where new streets meet it, each in its nearest stretch
export function addJoints(pts, joints) {
  const out = [...pts];
  for (const p of joints) {
    let best = Infinity,
      at = 1;
    for (let i = 1; i < out.length; i++) {
      const [a, b] = [out[i - 1], out[i]],
        d = [b[0] - a[0], b[1] - a[1]],
        t = Math.max(0, Math.min(1, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / (d[0] * d[0] + d[1] * d[1] || 1))),
        gap = Math.hypot(a[0] + d[0] * t - p[0], a[1] + d[1] * t - p[1]);
      if (gap < best) [best, at] = [gap, i];
    }
    out.splice(at, 0, p);
  }
  return out;
}
