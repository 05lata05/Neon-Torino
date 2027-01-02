// Validate the committed Unreal import and reproduce it from the current map.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { isDeepStrictEqual } from 'node:util';
import validator from 'gltf-validator';
import { buildGameplayData } from '../tools/gameplay_data.mjs';
import { footprint, PIECE_NAMES, reachable } from '../tools/shop_interiors.mjs';
import { bays, facadeMaterial, facadeType, floorsOf, floorV } from '../tools/facades.mjs';
import { boundingRect, clipConvex, roofModel } from '../tools/roofs.mjs';
import { buildFacadeLayout, groundFloor, units, upperFloor } from '../tools/facade_kit.mjs';
import { buildLandmarkRefs, findSantuario } from '../tools/landmark_refs.mjs';
import { createHash } from 'node:crypto';

async function readExport(file) {
  const bytes = readFileSync(file);
  const { issues } = await validator.validateBytes(bytes, { format: 'glb', maxIssues: 0 });
  const firstErrors = issues.messages.filter(issue => issue.severity === 0).slice(0, 5);
  const details = firstErrors.map(issue => issue.pointer + ' ' + issue.message).join('\n');
  assert.equal(issues.numErrors, 0, file + ': ' + details);

  // A GLB starts with a 12-byte header followed by the JSON chunk's 8-byte header.
  const jsonEnd = 20 + bytes.readUInt32LE(12);
  const document = JSON.parse(bytes.toString('utf8', 20, jsonEnd));
  for (const material of document.materials ?? []) {
    const color = material.pbrMetallicRoughness?.baseColorFactor;
    // Linear colour conversion can vary in the last decimal place across JS runtimes.
    if (color) material.pbrMetallicRoughness.baseColorFactor = color.map(c => Number(c.toFixed(12)));
  }
  return { document, remainingChunks: bytes.subarray(jsonEnd) };
}

// A shared junction, a geometry crossing without a shared vertex, and a reverse-only way.
// The current district contains no reverse-only ways, so a real-data snapshot alone cannot test that case.
const road = (pts, oneway = 0, cls = 'R', maxSpeedKmh) => ({ pts, oneway, cls, lanes: 0, name: null, maxSpeedKmh });
const junction = [10, 0];
const sample = buildGameplayData(
  { TW: [], TR: [], TS: [], BS: [] },
  [
    road([[0, 0], junction, [20, 0]], 0, 'R', 30),
    road([junction, [10, 10]], 1),
    road([[10, -10], junction], -1),
    road([
      [5, -5],
      [5, 5],
    ]),
    road([junction, [99, 99]], 0, 'X'),
  ],
  [0, 0],
  point => point,
);
assert.deepEqual(sample.roadGraph.nodes, [[0, 0], junction, [20, 0], [10, 10], [10, -10], [5, -5], [5, 5]]);
assert.deepEqual(sample.roadGraph.edges, [
  [0, 1, 0],
  [1, 0, 0],
  [1, 2, 0],
  [2, 1, 0],
  [1, 3, 1],
  [1, 4, 2],
  [5, 6, 3],
  [6, 5, 3],
]);
assert.equal(sample.roadGraph.streets[0].lanes, null);
assert.deepEqual(sample.shopSigns, []);
assert.deepEqual(sample.streetFurniture, { trees: [], streetLamps: [], benches: [], wasteBins: [] });
// Trees keep the OSM genus when it is mapped (Unreal picks the species model from it); untagged trees have none.
const trees = buildGameplayData(
  {
    TW: [],
    TR: [],
    TS: [],
    BS: [],
    SF: {
      trees: [
        ['1', 2, 3, 'Platanus'],
        ['2', 4, 5],
      ],
    },
  },
  [],
  [0, 0],
  point => point,
).streetFurniture.trees;
assert.deepEqual(trees, [
  { osmNodeId: '1', position: [2, 3], genus: 'Platanus' },
  { osmNodeId: '2', position: [4, 5] },
]);
assert.deepEqual(
  sample.roadGraph.streets.map(street => street.maxSpeedKmh),
  [30, null, null, null],
);

// Roofs: a 20 x 10 m house turned by 30°, gabled and hipped; courtyards and L shapes stay flat.
const turn = ([x, y]) => [x * Math.cos(0.5236) - y * Math.sin(0.5236) + 100, x * Math.sin(0.5236) + y * Math.cos(0.5236) + 50];
const house = [
  [-10, -5],
  [10, -5],
  [10, 5],
  [-10, 5],
].map(turn);
const rect = boundingRect(house);
assert.ok(Math.abs(rect.A - 10) < 1e-6 && Math.abs(rect.B - 5) < 1e-6, 'bounding rectangle of a turned house');
const near = (a, b) => Math.abs(a - b) < 1e-6;
const gabled = roofModel(house, [], ['gabled', 0, 0, '']);
assert.ok(near(gabled.h, 5 * Math.tan(Math.PI / 6)), 'default roof height: 30° slope');
assert.ok(near(gabled.z(turn([0, 0])), gabled.h) && near(gabled.z(turn([10, 0])), gabled.h), 'gabled: ridge reaches the gable ends');
assert.ok(near(gabled.z(turn([0, 5])), 0), 'gabled: eaves on the long sides');
const hipped = roofModel(house, [], ['hipped', 3, 0, '']);
assert.ok(near(hipped.z(turn([0, 0])), 3) && near(hipped.z(turn([10, 0])), 0), 'hipped: slopes at the ends too, roof:height used');
assert.equal(roofModel(house, [], ['gabled', 0, 2, 'across']).h, 6, 'roof:levels gives the height');
assert.equal(roofModel(house, [[turn([-2, -2]), turn([2, -2]), turn([2, 2])]], ['gabled', 0, 0, '']), null, 'courtyard: flat');
const lShape = [
  [0, 0],
  [20, 0],
  [20, 4],
  [4, 4],
  [4, 20],
  [0, 20],
];
assert.equal(roofModel(lShape, [], ['gabled', 0, 0, '']), null, 'far from rectangular: flat');
assert.equal(roofModel(house, [], 0), null, 'no tags, not small: flat');
// the roof pieces cover the footprint exactly
const tri = [house[0], house[1], house[2]];
const pieceArea = p => Math.abs(p.reduce((s, q, i) => s + q[0] * p[(i + 1) % p.length][1] - p[(i + 1) % p.length][0] * q[1], 0) / 2);
const covered = hipped.pieces
  .map(p => clipConvex(tri, p))
  .filter(Boolean)
  .reduce((s, p) => s + pieceArea(p), 0);
assert.ok(Math.abs(covered - 100) < 1e-6, 'roof pieces cover the footprint without gaps or overlaps');

// Facades: type from use, kind and period; UVs that count floors and window bays.
assert.equal(facadeType('r', 0, 7, false), 'block', 'tall apartment building: 1950s–70s block');
assert.equal(facadeType('r', 0, 2, true), 'historic', 'low house with a pitched roof: historic');
assert.equal(facadeType('u', 0, 3, false), 'block', 'flat roof: block');
assert.equal(facadeType('I', 0, 2, false), 'industrial');
assert.equal(facadeType('r', 1, 5, false), 'church', 'the building kind wins over the use');
assert.equal(facadeType('u', 4, 3, false), 'public');
assert.equal(facadeMaterial('block', true, [10, 20]), 'Facade_Block_Brick', 'brick walls from OSM');
assert.equal(facadeMaterial('church', false, [10, 20]), 'Facade_Church');
assert.equal(facadeMaterial('historic', false, [10, 20]), facadeMaterial('historic', false, [10.2, 19.9]), 'colour stable');
assert.deepEqual(floorsOf(6, 0, 19), { g: 4, f: 3 }, 'ground floor 4 m, then 3 m');
assert.ok(near(floorV(4, { g: 4, f: 3 }), 1) && near(floorV(19, { g: 4, f: 3 }), 6), 'V counts floors');
assert.ok(near(floorsOf(1, 1, 19).f, 19) && near(floorV(9.5, floorsOf(1, 1, 19)), 0.5), 'single tall floor');
assert.equal(bays(10), 3, 'whole window bays per wall');
assert.ok(near(bays(1), 1 / 3), 'short walls keep their width');

// Facade kit layout: walls in 1.5 m units, the upper-floor rhythm, shop fronts and the entrance on the ground floor.
assert.deepEqual(units(10), { n: 6, scale: 10 / 9 }, 'whole units, stretched to fill the wall');
assert.deepEqual(units(1), { n: 1, scale: 1 / 1.5 }, 'a short wall is one unit');
assert.equal(upperFloor(10, 'street'), 'WWBWWBWW', 'window, French window, window, leftovers at the ends');
assert.equal(upperFloor(3, 'other'), 'WWW');
assert.equal(upperFloor(2, 'party'), 'XX');
assert.deepEqual(groundFloor(10, 'street', [0, 1], true), {
  pieces: 'SSEWW',
  placed: [
    { shop: 0, piece: 0 },
    { shop: 1, piece: 1 },
  ],
});
assert.deepEqual(groundFloor(2, 'street', [0]), { pieces: 'WW', placed: [] }, 'no room for a shop front');
assert.equal(groundFloor(3, 'party', [0], true).pieces, 'XXX', 'nothing opens on a party wall');
{
  // a 30 x 12 m block between a street (south) and a neighbour (west), a shop on its street side
  const block = [
    [0, 0],
    [30, 0],
    [30, 12],
    [0, 12],
  ];
  const neighbour = [
    [-10, 0],
    [0, 0],
    [0, 12],
    [-10, 12],
  ];
  const { layout, stats } = buildFacadeLayout(
    [
      { index: 0, outer: block, holes: [], levels: 5, height: 16, material: 'Facade_Block_Ochre', block: true, floors: { g: 4, f: 3 } },
      { index: 1, outer: neighbour, holes: [], levels: 2, height: 6, material: 'Facade_Historic_Ochre', block: false },
    ],
    [
      {
        pts: [
          [-50, 20],
          [80, 20],
        ],
        reach: 6.5,
      },
    ],
    [
      ['n1', 'Panetteria', 'shop=bakery', null, [24, 14]],
      ['n2', 'Upstairs', 'office=company', 2, [5, 14]],
    ],
    [0, 0],
    point => point,
  );
  assert.equal(layout.buildings.length, 1, 'only the kit buildings');
  const walls = layout.buildings[0].walls;
  assert.deepEqual(
    walls.map(w => w.kind),
    ['other', 'other', 'street', 'party'],
  );
  const front = walls[2];
  assert.deepEqual(front.normal, [0, 1], 'outward normal towards the street');
  assert.equal(front.upper, upperFloor(20, 'street'));
  assert.deepEqual(front.shops, [{ piece: 3, osmId: 'n1', name: 'Panetteria', category: 'shop=bakery' }], 'shop front near its point');
  assert.ok(front.ground.includes('E'), 'the entrance on the street wall');
  assert.equal(stats.shops, 1, 'a shop above the ground floor gets no shop front');
  const low = buildFacadeLayout(
    [{ index: 0, outer: block, holes: [], levels: 2, height: 6, material: 'Facade_Block_Ochre', block: true, floors: { g: 3, f: 3 } }],
    [
      {
        pts: [
          [-50, 20],
          [80, 20],
        ],
        reach: 6.5,
      },
    ],
    [['n1', 'Panetteria', 'shop=bakery', null, [24, 14]]],
    [0, 0],
    point => point,
  ).layout.buildings[0];
  assert.equal(low.groundFloorHeight, 3);
  assert.ok(!/[SE]/.test(low.walls.map(w => w.ground).join('')), 'no 4 m tall pieces on a 3 m ground floor');
}

const root = fileURLToPath(new URL('../', import.meta.url));
const temporary = mkdtempSync(path.join(tmpdir(), 'neon-torino-export-'));
try {
  const freshFile = path.join(temporary, 'fresh.glb');
  const freshData = path.join(temporary, 'gameplay.json');
  const freshFacades = path.join(temporary, 'facades.json');
  const freshShops = path.join(temporary, 'shops.json');
  execFileSync(process.execPath, [path.join(root, 'tools/export_gltf.mjs'), freshFile, freshData, freshFacades, freshShops], {
    stdio: 'inherit',
  });
  const fresh = await readExport(freshFile);
  const committed = await readExport(path.join(root, 'unreal/import/santa_rita.glb'));
  const stale = 'The committed 3D export is out of date. Run npm run unreal and commit the regenerated GLB.';
  assert.ok(isDeepStrictEqual(committed.document, fresh.document), stale);
  assert.ok(committed.remainingChunks.equals(fresh.remainingChunks), stale);
  const data = JSON.parse(readFileSync(freshData, 'utf8'));
  assert.deepEqual(data.coordinates.originMapMetres, fresh.document.extras.origin.mapMetres);
  const map = JSON.parse(readFileSync(path.join(root, 'data/torino.json'), 'utf8'));
  const [east, south] = data.coordinates.originMapMetres;
  const local = ([x, y]) => [x - east, y - south];
  assert.deepEqual(
    data.roadGraph.streets,
    map.R.filter(([cls]) => cls !== 'X').map(([cls, oneway, name, lanes, , maxSpeedKmh]) => ({
      class: cls,
      name: map.names[name] ?? null,
      lanes: lanes || null,
      oneway,
      maxSpeedKmh: maxSpeedKmh ?? null,
    })),
  );
  assert.deepEqual(
    data.tramTracks,
    map.TW.map(points => points.map(local)),
  );
  assert.deepEqual(
    data.tramLines,
    map.TR.map(([line, points]) => ({ line, points: points.map(local) })),
  );
  const expectedStops = rows => rows.map(([x, y, name]) => ({ name, position: local([x, y]) }));
  assert.deepEqual(data.tramStops, expectedStops(map.TS));
  assert.deepEqual(data.busStops, expectedStops(map.BS));
  const expectedFurniture = rows =>
    rows.map(([osmNodeId, x, y, genus]) => ({ osmNodeId, position: local([x, y]), ...(genus ? { genus } : {}) }));
  const places = JSON.parse(readFileSync(path.join(root, 'art/placements.json'), 'utf8')).props;
  const ownTrees = Object.values(places)
    .filter(p => p.ownTrees)
    .map(p => p.instead);
  const inRing = ([x, y], ring) =>
    ring.reduce((hit, [x1, y1], i) => {
      const [x0, y0] = ring.at(i - 1);
      return y0 > y !== y1 > y && x < ((x1 - x0) * (y - y0)) / (y1 - y0) + x0 ? !hit : hit;
    }, false);
  assert.ok(
    map.SF.trees.some(([, x, y]) => ownTrees.some(r => inRing(local([x, y]), r))),
    'ownTrees covers no tree',
  );
  for (const kind of ['trees', 'streetLamps', 'benches', 'wasteBins']) {
    assert.ok(map.SF[kind].length > 0, 'Missing mapped ' + kind);
    // a place with `ownTrees` in art/placements.json lists the map's trees itself: they are not planted twice
    const mapped = expectedFurniture(map.SF[kind]).filter(t => kind !== 'trees' || !ownTrees.some(r => inRing(t.position, r)));
    assert.deepEqual(data.streetFurniture[kind], mapped);
  }
  const signs = JSON.parse(readFileSync(path.join(root, 'data/santa_rita_shop_signs.json'), 'utf8'));
  assert.ok(signs.length > 0, 'Missing shop and venue data');
  assert.equal(new Set(signs.map(([id]) => id)).size, signs.length);
  assert.deepEqual(
    data.shopSigns,
    signs.map(([osmId, name, category, level, point]) => ({ osmId, name, category, level, position: local(point) })),
  );
  const stored = readFileSync(path.join(root, 'unreal/import/santa_rita_data.json'), 'utf8');
  assert.ok(stored === readFileSync(freshData, 'utf8'), 'Gameplay export is stale. Run npm run unreal.');
  const facades = readFileSync(freshFacades, 'utf8');
  const layout = JSON.parse(facades);
  assert.deepEqual(layout.coordinates.originMapMetres, data.coordinates.originMapMetres);
  assert.ok(layout.buildings.length > 0, 'Missing facade kit buildings');
  for (const b of layout.buildings)
    for (const w of b.walls) {
      const width = s => [...s].reduce((sum, c) => sum + layout.pieces[c].units, 0) * layout.unit * w.scale;
      const len = Math.hypot(w.to[0] - w.from[0], w.to[1] - w.from[1]);
      assert.ok(Math.abs(width(w.ground) - len) < 0.05 && Math.abs(width(w.upper) - len) < 0.05, 'pieces fill the wall');
      for (const s of w.shops || []) assert.ok('SDO'.includes(w.ground[s.piece]), 'a shop is on a shop front or in an open one');
    }
  // `openFront`: a wall without ground floor pieces, where the art track has a shop one walks into
  const placedModels = Object.values(JSON.parse(readFileSync(path.join(root, 'art/placements.json'), 'utf8')).landmarks);
  const openWalls = layout.buildings.flatMap(b => b.walls).filter(w => w.ground.includes('O'));
  assert.equal(openWalls.length, placedModels.filter(l => l.openFront).length, 'one open wall for each openFront');
  for (const w of openWalls) assert.ok(/^O+$/.test(w.ground) && !w.upper.includes('O'), 'only the ground floor is open');
  const storedFacades = readFileSync(path.join(root, 'unreal/import/santa_rita_facades.json'), 'utf8');
  assert.ok(storedFacades === facades, 'Facade layout export is stale. Run npm run unreal.');

  // the shops one can enter: every open front of the kit has its room, nothing sticks out of a room or overlaps, the till is reached
  const shopText = readFileSync(freshShops, 'utf8');
  assert.ok(
    readFileSync(path.join(root, 'unreal/import/santa_rita_shops.json'), 'utf8') === shopText,
    'Shop export is stale. Run npm run unreal.',
  );
  const shopFile = JSON.parse(shopText);
  assert.ok(
    shopFile.shops.length > 350 && shopFile.shops.filter(s => s.category === 'shop=supermarket').length >= 28,
    'shops one can enter',
  );
  const openFronts = layout.buildings.flatMap(b => b.walls).reduce((n, w) => n + [...w.ground].filter(c => c === 'D').length, 0);
  assert.equal(shopFile.shops.filter(s => !s.ownFront).length, openFronts, 'a room behind each open front');
  for (const s of shopFile.shops) {
    const [w, d] = s.size;
    const items = s.items.map(([p, ...at]) => [PIECE_NAMES[p], ...at]);
    const boxes = items.filter(i => i[0] !== 'Ceiling_Light').map(footprint);
    for (const [k, [x0, y0, x1, y1]] of boxes.entries()) {
      assert.ok(x0 > -0.06 && x1 < w + 0.06 && y0 > 0.2 && y1 < d + 0.01, `${s.name}: ${items[k][0]} sticks out of the room`);
      for (const [a0, b0, a1, b1] of boxes.slice(k + 1))
        assert.ok(
          Math.min(x1, a1) - Math.max(x0, a0) < 0.12 || Math.min(y1, b1) - Math.max(y0, b0) < 0.12,
          `${s.name}: ${items[k][0]} runs into another piece`,
        );
    }
    assert.ok(reachable({ items, till: s.till }, w, d, (s.front[0] + s.front[1]) / 2), s.name + ': the till cannot be reached');
    // where the shopkeeper stands no furniture does
    for (const [x, y] of s.keepers)
      assert.ok(
        x > 0.2 && x < w - 0.2 && y < d - 0.2 && !boxes.some(b => x > b[0] && x < b[2] && y > b[1] && y < b[3]),
        s.name + ': shopkeeper inside a piece',
      );
  }

  // Buildings that no longer stand are left out; the ground is open where a landmark goes below the street.
  const { document: city, remainingChunks } = await readExport(path.join(root, 'unreal/import/santa_rita.glb'));
  const bin = remainingChunks.subarray(8);
  // is there a triangle of these meshes over the point [east, south]?
  const covered = (pick, [px, pz]) =>
    city.meshes
      .filter(m => pick(m.name))
      .some(m =>
        m.primitives.some(({ attributes, indices }) => {
          const read = (accessor, width, Type) => {
            const a = city.accessors[accessor],
              v = city.bufferViews[a.bufferView],
              at = (v.byteOffset || 0) + (a.byteOffset || 0);
            return new Type(new Uint8Array(bin.subarray(at, at + a.count * width * Type.BYTES_PER_ELEMENT)).buffer);
          };
          const pos = read(attributes.POSITION, 3, Float32Array),
            idx = read(indices, 1, city.accessors[indices].componentType === 5125 ? Uint32Array : Uint16Array);
          for (let i = 0; i < idx.length; i += 3) {
            const t = [0, 1, 2].map(k => [pos[idx[i + k] * 3], pos[idx[i + k] * 3 + 2]]);
            const side = t.map((p, k) => (t[(k + 1) % 3][0] - p[0]) * (pz - p[1]) - (t[(k + 1) % 3][1] - p[1]) * (px - p[0]));
            if (side.every(v => v > 1e-6) || side.every(v => v < -1e-6)) return true;
          }
          return false;
        }),
      );
  const removed = JSON.parse(readFileSync(path.join(root, 'data/removed_buildings.json'), 'utf8')).buildings;
  assert.ok(removed.length > 0);
  for (const b of removed) assert.ok(!covered(n => n.startsWith('Buildings_'), b.at), b.place + ': a building that no longer stands');
  const { landmarks } = JSON.parse(readFileSync(path.join(root, 'art/placements.json'), 'utf8'));
  for (const [name, l] of Object.entries(landmarks)) {
    // one point, or one for each generated building the model stands for
    for (const at of l.replaces ? (Array.isArray(l.replaces[0]) ? l.replaces : [l.replaces]) : []) {
      assert.equal(
        covered(n => n.startsWith('Buildings_'), at),
        !!l.keepsGround,
        name + (l.keepsGround ? ': its ground floor is missing' : ': stands inside a generated building'),
      );
      if (l.keepsGround) {
        const kit = layout.buildings.filter(b =>
          inRing(
            at,
            b.walls.map(w => w.from),
          ),
        );
        assert.deepEqual(
          kit.map(b => [b.levels, b.height, b.material]),
          [[1, 4, l.keepsGround]],
          name + ': only the ground floor in the kit',
        );
      }
      assert.ok(
        covered(n => n.startsWith(l.hides + '_'), at),
        name + ': no generated volume to hide',
      );
    }
    if (l.opening) {
      // the middle of the widest corner that lies inside: a bent pond does not hold its own centre
      const cross = ([a, b, c]) => Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
      const corners = l.opening.map((_, i) => [0, 1, 2].map(k => l.opening[(i + k) % l.opening.length]));
      const middle = corners
        .map(t => ({ size: cross(t), at: [0, 1].map(k => (t[0][k] + t[1][k] + t[2][k]) / 3) }))
        .filter(t => inRing(t.at, l.opening))
        .sort((a, b) => b.size - a.size)[0].at;
      const at = l.replaces && !Array.isArray(l.replaces[0]) ? l.replaces : middle;
      assert.ok(!covered(n => n === 'Ground' || n.startsWith('Areas') || n.startsWith('Landmarks'), at), name + ': the ground is not open');
    }
    for (const id of l.replacesLandmarks || []) {
      const o = data.coordinates.originMapMetres,
        ring = map.L[id].outer,
        mid = [0, 1].map(i => ring.reduce((sum, p) => sum + p[i], 0) / ring.length - o[i]);
      assert.ok(!covered(n => /^(Landmarks_\d|Trees_)/.test(n), mid), `${name}: ${id} stays in the common meshes`);
      assert.ok(
        covered(n => n.startsWith(l.hides + '_'), mid),
        `${name}: no generated ${id} to hide`,
      );
    }
  }
  assert.ok(
    covered(n => n === 'Ground', [0, 0]),
    'ground at the start of the game',
  );

  // Landmark footprints for the art track (art/refs/, Git LFS): the Santuario is the church on piazza Santa Rita.
  const santuario = findSantuario(map);
  assert.equal(map.B[santuario.index][1], 1, 'the Santuario is a church');
  assert.ok(santuario.outer.length >= 4);
  const refs = buildLandmarkRefs(map, data.coordinates.originMapMetres);
  assert.deepEqual(Object.keys(refs), ['Santuario/Santuario_footprint.obj', 'Stadio_Grande_Torino/Stadio_Grande_Torino_footprint.obj']);
  for (const [rel, text] of Object.entries(refs)) {
    // every edge loop is closed and points at existing vertices
    const vertices = text.split('\n').filter(l => l.startsWith('v ')).length;
    const loops = text.split('\n').filter(l => l.startsWith('l '));
    assert.ok(loops.length > 0, rel + ': no outlines');
    for (const l of loops) {
      const ids = l.slice(2).split(' ').map(Number);
      assert.equal(ids[0], ids.at(-1), rel + ': open loop');
      assert.ok(
        ids.every(i => i >= 1 && i <= vertices),
        rel + ': bad vertex index',
      );
    }
    // the committed file is the LFS pointer in a checkout without LFS (GitHub check): compare its hash then
    // not committed yet (the nightly session cannot upload to Git LFS): nothing to compare
    if (!existsSync(path.join(root, 'art/refs', rel))) {
      console.log('art/refs/' + rel + ' is not committed yet: run npm run unreal and commit it.');
      continue;
    }
    const stored = readFileSync(path.join(root, 'art/refs', rel), 'utf8');
    const oid = stored.match(/^oid sha256:([0-9a-f]{64})$/m);
    const same = oid ? oid[1] === createHash('sha256').update(text).digest('hex') : stored === text;
    assert.ok(same, 'art/refs/' + rel + ' is stale. Run npm run unreal.');
  }
  console.log('Unreal export is valid and matches the current map.');
} finally {
  rmSync(temporary, { recursive: true, force: true });
}
