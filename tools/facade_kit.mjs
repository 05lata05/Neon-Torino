// Facade layout for the facade kit (art/ASSETS.md, A4): every outer wall of the 1950s–70s apartment blocks split
// into floors and bays, with the kit piece of each slot, for unreal/import/santa_rita_facades.json. Unreal places
// the pieces along the real footprints (box "Facade kit assembly in C++" in ROADMAP.md).
//
// From the data: the footprints, levels and heights of the export (same walls as the GLB), the facade material,
// the mapped shops and venues (data/santa_rita_shop_signs.json) and the roads.
// Rules: only buildings of facade type `block` (ground floor 4 m, then 3 m, the kit grid; the low ones with one
// or two levels have a 3 m ground floor and plain windows only: no shop front or entrance, which are 4 m tall);
// a wall is split in units of 1.5 m (the narrowest kit bay) and every piece is stretched along the wall by the same
// `scale` so the wall is filled exactly; a wall is a party wall when another building's footprint is right in front
// of it, a street wall when the first thing in front of it (within 30 m) is a road or its sidewalk.
//
// Invented details (not in the data): the bay rhythm of the upper floors (window, French window with balcony,
// window, repeated on street walls; plain windows on the other walls; blank party walls); one building entrance per
// building, in the middle of its longest street wall; ground-floor windows where there is no shop or entrance; a
// mapped shop gets a shop front on the nearest street wall of a block within 12 m, at the closest place to its point.

export const UNIT = 1.5; // metres: the narrowest kit bay
// piece letter → kit asset and width in units (art/ASSETS.md)
export const PIECES = {
  W: ['SM_Facade_Window_Shutter', 1],
  B: ['SM_Facade_FrenchWindow_Balcony', 2],
  S: ['SM_Facade_Ground_Shop', 3],
  D: ['SM_Shop_Front', 3], // a shop front one walks through, into a room of tools/shop_interiors.mjs
  E: ['SM_Facade_Ground_Entrance', 2],
  X: ['SM_Facade_Blank', 1],
  O: ['', 1], // nothing: the ground floor is open, a model of the art track stands there (openFront in art/placements.json)
};
export const SHOP_REACH = 12; // metres from a shop point to its wall
const STREET_REACH = 30; // metres probed in front of a wall

// whole units on a wall of length len, and the stretch that fills it exactly
export function units(len) {
  const n = Math.max(1, Math.floor(len / UNIT + 1e-9));
  return { n, scale: len / (n * UNIT) };
}

// upper floor of a wall of n units: street walls repeat window + French window + window, the leftover units are
// windows split between the two ends; other walls have windows only; party walls are blank
export function upperFloor(n, kind) {
  if (kind === 'party') return 'X'.repeat(n);
  if (kind !== 'street') return 'W'.repeat(n);
  const groups = Math.floor(n / 4),
    rest = n - groups * 4,
    before = Math.floor(rest / 2);
  return 'W'.repeat(before) + 'WBW'.repeat(groups) + 'W'.repeat(rest - before);
}

// ground floor of a wall of n units: shop fronts at the wanted units (start unit wished for each shop, in order),
// an entrance near the middle if asked, windows elsewhere (blank on party walls). Returns the pieces and, for each
// placed shop, its index in `shops` and the index of its piece.
export function groundFloor(n, kind, shops = [], entrance = false) {
  if (kind === 'party') return { pieces: 'X'.repeat(n), placed: [] };
  const slot = new Array(n).fill(null);
  const free = (at, w) => at >= 0 && at + w <= n && slot.slice(at, at + w).every(s => s === null);
  // the free start closest to the wished one
  const near = (want, w) => {
    for (let d = 0; d < n; d++) for (const at of [want - d, want + d]) if (free(at, w)) return at;
    return -1;
  };
  const take = (at, w, v) => {
    for (let k = 0; k < w; k++) slot[at + k] = k ? '' : v;
  };
  shops.forEach((want, i) => {
    const at = near(Math.min(Math.max(0, want), n - 3), 3);
    if (at >= 0) take(at, 3, { shop: i });
  });
  if (entrance) {
    const at = near(Math.floor((n - 2) / 2), 2);
    if (at >= 0) take(at, 2, 'E');
  }
  let pieces = '';
  const placed = [];
  for (const s of slot) {
    if (s === '') continue;
    if (s === null) pieces += 'W';
    else if (s === 'E') pieces += 'E';
    else {
      placed.push({ shop: s.shop, piece: pieces.length });
      pieces += 'S';
    }
  }
  return { pieces, placed };
}

// --------------------------------------------------------------- the whole district
const segDist = (p, a, b) => {
  const dx = b[0] - a[0],
    dy = b[1] - a[1],
    l2 = dx * dx + dy * dy;
  const t = l2 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) : 0;
  return { d: Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy), t };
};
const inRing = (p, r) => {
  let c = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++)
    if (r[i][1] > p[1] !== r[j][1] > p[1] && p[0] < ((r[j][0] - r[i][0]) * (p[1] - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c;
  return c;
};
// a uniform grid over things with a bounding box, to find the ones near a point
function grid(items, box, cell = 40) {
  const g = new Map();
  items.forEach((it, i) => {
    const [x0, y0, x1, y1] = box(it, i);
    for (let x = Math.floor(x0 / cell); x <= Math.floor(x1 / cell); x++)
      for (let y = Math.floor(y0 / cell); y <= Math.floor(y1 / cell); y++) {
        const k = x + ',' + y;
        if (!g.has(k)) g.set(k, []);
        g.get(k).push(i);
      }
  });
  return p => g.get(Math.floor(p[0] / cell) + ',' + Math.floor(p[1] / cell)) || [];
}
const bboxOf = r => [
  Math.min(...r.map(p => p[0])),
  Math.min(...r.map(p => p[1])),
  Math.max(...r.map(p => p[0])),
  Math.max(...r.map(p => p[1])),
];

// buildings: [{ index, outer, holes, levels, height, material, block, floors }] in map metres, every building of the export
// (block = gets the kit); roads: [{ pts, reach }] with reach = half the road plus its sidewalk;
// isOpen(p, q): true for a wall whose ground floor is left open;
// shops: rows of data/santa_rita_shop_signs.json; toLocal: map metres → the export's local metres
export function buildFacadeLayout(buildings, roads, shops, origin, toLocal, isOpen = () => false) {
  const boxes = buildings.map(b => bboxOf(b.outer));
  const nearBuildings = grid(buildings, (_, i) => boxes[i]);
  const insideOther = (p, self) =>
    nearBuildings(p).some(i => {
      if (i === self) return false;
      const [x0, y0, x1, y1] = boxes[i];
      if (p[0] < x0 || p[0] > x1 || p[1] < y0 || p[1] > y1) return false;
      const b = buildings[i];
      return inRing(p, b.outer) && !b.holes.some(h => inRing(p, h));
    });
  const segs = [];
  for (const r of roads) for (let i = 0; i + 1 < r.pts.length; i++) segs.push({ a: r.pts[i], b: r.pts[i + 1], reach: r.reach });
  const pad = s => {
    const [x0, y0, x1, y1] = bboxOf([s.a, s.b]);
    return [x0 - s.reach, y0 - s.reach, x1 + s.reach, y1 + s.reach];
  };
  const nearSegs = grid(segs, pad);
  const onRoad = p => nearSegs(p).some(i => segDist(p, segs[i].a, segs[i].b).d <= segs[i].reach);

  // the walls of the kit buildings, with what is in front of them
  const out = [];
  const walls = [];
  for (const [self, b] of buildings.entries()) {
    if (!b.block) continue;
    const ring = b.outer;
    const ws = [];
    for (let i = 0; i < ring.length; i++) {
      const p = ring[i],
        q = ring[(i + 1) % ring.length],
        len = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (len < 0.01) continue;
      let nx = (q[1] - p[1]) / len,
        ny = -(q[0] - p[0]) / len;
      const mid = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
      if (inRing([mid[0] + nx * 0.05, mid[1] + ny * 0.05], ring)) {
        nx = -nx;
        ny = -ny;
      }
      const ahead = d => [mid[0] + nx * d, mid[1] + ny * d];
      let kind = 'other';
      if (insideOther(ahead(0.6), self)) kind = 'party';
      else
        for (let d = 1; d <= STREET_REACH; d++) {
          if (insideOther(ahead(d), self)) break;
          if (onRoad(ahead(d))) {
            kind = 'street';
            break;
          }
        }
      const w = { p, q, len, normal: [nx, ny], kind, tall: b.floors.g >= 4, shops: [], ...units(len) };
      ws.push(w);
      walls.push(w);
    }
    out.push({ b, walls: ws });
  }

  // each mapped shop on the ground floor (or of unknown floor) to its nearest street wall within reach
  const streetWalls = walls.filter(w => w.kind === 'street' && w.tall);
  const nearWalls = grid(streetWalls, w => {
    const [x0, y0, x1, y1] = bboxOf([w.p, w.q]);
    return [x0 - SHOP_REACH, y0 - SHOP_REACH, x1 + SHOP_REACH, y1 + SHOP_REACH];
  });
  for (const [osmId, name, category, level, point] of shops) {
    if (level !== 0 && level !== null) continue;
    let best = null;
    for (const i of nearWalls(point)) {
      const w = streetWalls[i],
        { d, t } = segDist(point, w.p, w.q);
      if (d <= SHOP_REACH && (!best || d < best.d)) best = { w, d, t };
    }
    if (best) best.w.shops.push({ osmId, name, category, at: best.t * best.w.len });
  }

  const r2 = v => Math.round(v * 100) / 100;
  const r3 = v => Math.round(v * 1000) / 1000 + 0; // + 0: no -0 in the JSON
  const stats = { buildings: 0, walls: 0, street: 0, party: 0, shops: 0, unplacedShops: 0 };
  const result = [];
  for (const { b, walls: ws } of out) {
    // the entrance: in the middle of the longest street wall that still has room after its shops
    const street = ws.filter(w => w.kind === 'street' && w.tall).sort((a, c) => c.len - a.len);
    const door = street.find(w => w.n - 3 * w.shops.length >= 2);
    const json = [];
    for (const w of ws) {
      w.shops.sort((a, c) => a.at - c.at);
      const { pieces, placed } = groundFloor(
        w.n,
        w.kind,
        w.shops.map(s => Math.round(s.at / (UNIT * w.scale) - 1.5)),
        w === door,
      );
      stats.walls++;
      if (w.kind === 'street') stats.street++;
      if (w.kind === 'party') stats.party++;
      stats.shops += placed.length;
      stats.unplacedShops += w.shops.length - placed.length;
      json.push({
        from: toLocal(w.p).map(r2),
        to: toLocal(w.q).map(r2),
        normal: w.normal.map(r3),
        kind: w.kind,
        scale: Math.round(w.scale * 1e5) / 1e5,
        ground: isOpen(w.p, w.q) ? 'O'.repeat(w.n) : pieces,
        upper: upperFloor(w.n, w.kind),
        ...(placed.length
          ? {
              shops: placed.map(({ shop, piece }) => {
                const s = w.shops[shop];
                return { piece, osmId: s.osmId, name: s.name, category: s.category };
              }),
            }
          : {}),
      });
    }
    stats.buildings++;
    result.push({
      building: b.index,
      material: b.material,
      levels: b.levels,
      groundFloorHeight: b.floors.g,
      floorHeight: b.floors.f,
      height: b.height,
      walls: json,
    });
  }
  return {
    layout: {
      version: 1,
      coordinates: { units: 'metres', axes: ['east', 'south'], originMapMetres: origin },
      attribution: '© OpenStreetMap contributors (ODbL)',
      unit: UNIT,
      pieces: Object.fromEntries(Object.entries(PIECES).map(([k, [asset, w]]) => [k, { asset, units: w }])),
      buildings: result,
    },
    stats,
  };
}
