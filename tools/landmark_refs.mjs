// Exports the real OpenStreetMap outlines of the Santa Rita landmarks as .obj files for the art track (Blender):
// art/refs/Santuario/Santuario_footprint.obj and art/refs/Stadio_Grande_Torino/Stadio_Grande_Torino_footprint.obj.
// The artist models SM_Santuario_SantaRita and SM_Stadio_Grande_Torino_Details (art/ASSETS.md) on top of them.
// Usage: node tools/landmark_refs.mjs [out dir] (default: art/refs). `npm run unreal` runs it too.
//
// What is in a file: one object per outline, as closed edge loops on the ground (no faces), in metres at real size.
// - Santuario: the church building nearest to piazza Santa Rita in data/torino.json (B, kind 1), with its courtyards,
//   on the map's 2 m grid for buildings (data/torino.json does not keep the finer OSM points).
// - Stadium: the stadium outline and its inner ring (L.stadium), the pitch, the Torre Maratona.
// Invented details (not in the data): none. The pivot of each file is a choice of ours: the centre of the footprint's
// bounding box at ground level, rounded to the map's 0.5 m; its position in the city is written in the file header in
// the same local [east, south] metres as unreal/import/santa_rita_data.json, so the code can place the model there.
//
// Axes: .obj is Y up (x = east, y = up, z = south, as the glTF). Blender's default .obj import turns it into
// X = east, Y = north, Z = up. Map data © OpenStreetMap contributors, ODbL.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

// same encoding as tools/export_gltf.mjs and src/world/map.js
function decPoly(s, q) {
  const pts = [];
  let i = 0,
    x = 0,
    y = 0;
  const num = () => {
    let r = 0,
      sh = 0,
      b;
    do {
      b = s.charCodeAt(i++) - 63;
      r |= (b & 31) << sh;
      sh += 5;
    } while (b >= 32);
    return r & 1 ? ~(r >> 1) : r >> 1;
  };
  while (i < s.length) {
    x += num();
    y += num();
    pts.push([x * q, y * q]);
  }
  return pts;
}
const centroid = r => r.reduce((a, p) => [a[0] + p[0] / r.length, a[1] + p[1] / r.length], [0, 0]);
// drops repeated points and the closing point, so every loop is a clean ring
const ring = r =>
  r.filter((p, i) => {
    const q = r[(i + 1) % r.length];
    return Math.hypot(q[0] - p[0], q[1] - p[1]) > 0.01;
  });

// piazza Santa Rita, the same point the browser game uses for its church (src/world/map.js, CHURCH)
const SANTUARIO_LATLON = [45.046, 7.64694];
const SANTUARIO_MAX_DISTANCE = 40; // metres: the church must be on the square, or the data has changed

// the Santuario: the church building (B kind 1) nearest to the square
export function findSantuario(data) {
  const [lat, lon] = SANTUARIO_LATLON;
  const at = [(lon - data.origin[1]) * data.k[0], (data.origin[0] - lat) * data.k[1]];
  let best = null;
  for (const [index, b] of data.B.entries()) {
    if (b[1] !== 1) continue;
    const outer = decPoly(b[2], data.qb),
      c = centroid(outer),
      d = Math.hypot(c[0] - at[0], c[1] - at[1]);
    if (!best || d < best.distance) best = { index, levels: b[0], outer, holes: b.slice(3).map(s => decPoly(s, data.qb)), distance: d };
  }
  if (!best || best.distance > SANTUARIO_MAX_DISTANCE) throw new Error('Santuario not found near piazza Santa Rita in data/torino.json');
  return best;
}

// the outlines of each landmark: [object name, ring] in map metres, and the notes for the header
export function landmarkOutlines(data) {
  const s = findSantuario(data);
  const st = data.L.stadium,
    tower = data.L.maratonaTower;
  if (!st || !tower) throw new Error('Stadium landmarks missing from data/torino.json');
  return [
    {
      folder: 'Santuario',
      asset: 'SM_Santuario_SantaRita',
      title: 'Santuario di Santa Rita da Cascia',
      notes: [
        `OSM building tagged as a church; GLB building index ${s.index}; levels in the map data: ${s.levels}.`,
        `Outline on the map's ${data.qb} m grid (data/torino.json rounds buildings to it): small steps and spikes are rounding, check the photos.`,
        'The game shows it today as a generated volume of this footprint.',
      ],
      loops: [['Santuario_Footprint', s.outer], ...s.holes.map((h, i) => [`Santuario_Courtyard_${i + 1}`, h])],
    },
    {
      folder: 'Stadio_Grande_Torino',
      asset: 'SM_Stadio_Grande_Torino_Details',
      title: st.name,
      notes: [
        "Outlines on the map's 0.5 m grid.",
        'Stadium_Outer: the outer edge of the stands; Stadium_Inner: the inner edge (around the pitch).',
        `Torre_Maratona: OSM height ${tower.tags?.height || tower.h} m. The stands are a single 28 m volume in the game today.`,
      ],
      loops: [
        ['Stadium_Outer', st.outer],
        ...(st.holes || []).map((h, i) => [i ? `Stadium_Inner_${i + 1}` : 'Stadium_Inner', h]),
        ...(st.pitch ? [['Pitch', st.pitch]] : []),
        ['Torre_Maratona', tower.outer],
      ],
    },
  ];
}

const fmt = v => {
  const r = Math.round(v * 1000) / 1000;
  return Object.is(r, -0) ? '0' : String(r);
};

// .obj text of one landmark; origin = the GLB origin in map metres (coordinates.originMapMetres)
export function landmarkObj(landmark, origin) {
  const all = landmark.loops.flatMap(([, r]) => r),
    xs = all.map(p => p[0]),
    ys = all.map(p => p[1]),
    half = v => Math.round(v * 2) / 2,
    pivot = [half((Math.min(...xs) + Math.max(...xs)) / 2), half((Math.min(...ys) + Math.max(...ys)) / 2)],
    size = [Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)];
  const lines = [
    `# ${landmark.title}: real OpenStreetMap outlines for ${landmark.asset} (art/ASSETS.md)`,
    '# Generated by tools/landmark_refs.mjs from data/torino.json (npm run unreal): do not edit by hand.',
    '# Map data (c) OpenStreetMap contributors, ODbL.',
    "# Metres, real size. Y up (x = east, z = south): Blender's default .obj import gives X = east, Y = north, Z = up.",
    '# Closed edge loops on the ground (y = 0), one object per outline: trace or extrude them in Blender.',
    `# Pivot (0, 0, 0): centre of the bounding box at ground level. Bounding box ${fmt(size[0])} x ${fmt(size[1])} m (east x north).`,
    `# Pivot in the city: [east, south] = [${fmt(pivot[0] - origin[0])}, ${fmt(pivot[1] - origin[1])}] m from the GLB origin`,
    '# (same local metres as unreal/import/santa_rita_data.json).',
    ...landmark.notes.map(n => '# ' + n),
  ];
  let base = 1;
  for (const [name, raw] of landmark.loops) {
    const r = ring(raw);
    lines.push(`o ${name}`);
    for (const p of r) lines.push(`v ${fmt(p[0] - pivot[0])} 0 ${fmt(p[1] - pivot[1])}`);
    lines.push('l ' + [...r.keys(), 0].map(i => base + i).join(' '));
    base += r.length;
  }
  return lines.join('\n') + '\n';
}

// { relative path: text } for every landmark
export function buildLandmarkRefs(data, origin) {
  const out = {};
  for (const l of landmarkOutlines(data)) out[`${l.folder}/${l.folder}_footprint.obj`] = landmarkObj(l, origin);
  return out;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const outDir = process.argv[2] || path.join(ROOT, 'art', 'refs');
  const data = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'torino.json'), 'utf8'));
  const gameplay = JSON.parse(fs.readFileSync(path.join(ROOT, 'unreal/import/santa_rita_data.json'), 'utf8'));
  for (const [rel, text] of Object.entries(buildLandmarkRefs(data, gameplay.coordinates.originMapMetres))) {
    const file = path.join(outDir, rel);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, text);
    console.log(`wrote ${path.relative(ROOT, file)}`);
  }
}
