// Exports Santa Rita from data/torino.json to a glTF file (unreal/import/santa_rita.glb) for the Unreal Engine prototype.
// Usage: node tools/export_gltf.mjs [out.glb [gameplay.json [facades.json]]]. Without arguments, write all three
// Unreal imports (the facade kit layout comes from tools/facade_kit.mjs).
//
// What goes in (real data): roads with their widths, green areas, water, pitches, parking, buildings with their
// real footprints, courtyards and heights (OSM levels or Arpa Piemonte), the Santa Rita landmarks.
// Invented details (not from data): sidewalks are a fixed 3 m strip along every road, with a stone kerb 30 cm wide that
// stands 7 cm over the road, everywhere but across a side street; the stadium stands are a
// single 28 m block; buildings without any height data get levels from their size (same rule as the browser game);
// roof colours; the cornice of the flat roofs (a 25 cm slab, 55 cm deep); the Parco Rignon trees are simple shapes; roof heights and the
// roofs of small untagged buildings (see the comment at the top of tools/roofs.mjs); the period and colour of the
// facades (see the comment at the top of tools/facades.mjs).
//
// glTF coordinates: metres, x = east, y = up, z = south (Unreal converts them to centimetres and Z-up on import).
// The origin is on the street next to piazza Santa Rita, where the browser game starts: put the Player Start there.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ShapeUtils, Vector2 } from 'three';
import { buildGameplayData } from './gameplay_data.mjs';
import { buildFacadeLayout } from './facade_kit.mjs';
import { buildShops, CEILING, FLOOR, FRONT, OPEN } from './shop_interiors.mjs';
import { findSantuario } from './landmark_refs.mjs';
import { bays, FACADE_MATERIALS, facadeMaterial, facadeType, floorsOf, floorV } from './facades.mjs';
import { clipConvex, roofModel, splitEdge } from './roofs.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = process.argv[2] || path.join(ROOT, 'unreal', 'import', 'santa_rita.glb');
const DATA_OUT = process.argv[3] || (!process.argv[2] && path.join(ROOT, 'unreal/import/santa_rita_data.json'));
const FACADES_OUT = process.argv[4] || (!process.argv[2] && path.join(ROOT, 'unreal/import/santa_rita_facades.json'));
const SHOPS_OUT = process.argv[5] || (!process.argv[2] && path.join(ROOT, 'unreal/import/santa_rita_shops.json'));
const DATA = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'torino.json'), 'utf8'));
// Buildings that no longer stand (data/removed_buildings.json), and the landmarks of the art track: `replaces` is a point
// inside the generated building the model takes the place of (or a list of them, when it stands for several), `opening`
// the outline of what it digs below the street, `openFront` the two ends of a wall whose ground floor is left open: the
// model behind it (a shop one walks into) has its own front
const REMOVED = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'removed_buildings.json'), 'utf8')).buildings;
const PLACED = JSON.parse(fs.readFileSync(path.join(ROOT, 'art', 'placements.json'), 'utf8'));
const LANDMARKS = Object.values(PLACED.landmarks);
const SHOPS = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/santa_rita_shop_signs.json'), 'utf8'));
const TILE = 250; // metres: meshes are split in tiles, so Unreal can cull and stream them

// ---------------------------------------------------------------- data decoding (same format as src/world/map.js)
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
const area = r => {
  let a = 0;
  for (let i = 0; i < r.length; i++) {
    const p = r[i],
      q = r[(i + 1) % r.length];
    a += p[0] * q[1] - q[0] * p[1];
  }
  return a / 2;
};
const centroid = r => {
  let x = 0,
    y = 0;
  for (const p of r) {
    x += p[0];
    y += p[1];
  }
  return [x / r.length, y / r.length];
};
const inRing = (p, r) => {
  let c = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++)
    if (r[i][1] > p[1] !== r[j][1] > p[1] && p[0] < ((r[j][0] - r[i][0]) * (p[1] - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c;
  return c;
};
const inPoly = (p, outer, holes) => inRing(p, outer) && !holes.some(h => inRing(p, h));
const clean = r => {
  const o = r.filter((p, i) => {
    const q = r[(i + 1) % r.length];
    return Math.hypot(q[0] - p[0], q[1] - p[1]) > 0.01;
  });
  return o.length >= 3 ? o : null;
};

// origin: the street point closest to the browser game's start (piazza Santa Rita + 18 m east, 34 m south)
const llToM = (lat, lon) => [(lon - DATA.origin[1]) * DATA.k[0], (DATA.origin[0] - lat) * DATA.k[1]];
const square = llToM(45.0467, 7.6466),
  want = [square[0] + 18, square[1] + 34];
const roads = DATA.R.map(r => ({
  cls: r[0],
  name: DATA.names[r[2]] ?? null,
  lanes: r[3],
  oneway: r[1],
  pts: decPoly(r[4], 1),
  maxSpeedKmh: r[5],
})).filter(r => r.pts.length >= 2);
let O = null,
  best = 1e9;
for (const r of roads)
  for (const p of r.pts) {
    const d = Math.hypot(p[0] - want[0], p[1] - want[1]);
    if (d < best) {
      best = d;
      O = p;
    }
  }

// ---------------------------------------------------------------- mesh building
const MATERIALS = {
  Ground: ['#6d7a5a', 0.95],
  Asphalt: ['#3a3d42', 0.85],
  Sidewalk: ['#a9a49b', 0.9],
  Kerb: ['#b9b6ae', 0.8],
  Grass: ['#5f8f3e', 0.95],
  Pitch: ['#3f8f45', 0.9],
  Water: ['#3a6f8f', 0.15],
  Parking: ['#55585d', 0.9],
  Rail: ['#7a6a58', 0.95],
  Path: ['#c2b49a', 0.95],
  ...FACADE_MATERIALS,
  Concrete: ['#c9ccd2', 0.85],
  Roof: ['#77736d', 0.95],
  Roof_Tiles: ['#a3472f', 0.9],
  Shop_Floor_Light: ['#d5d0c4', 0.3],
  Shop_Floor_Dark: ['#6b5f55', 0.3],
  Shop_Floor_Wood: ['#7a5233', 0.5],
  Shop_Wall_White: ['#e6e3dc', 0.9],
  Shop_Wall_Cream: ['#e8dabf', 0.9],
  Shop_Wall_Ochre: ['#d9a66e', 0.9],
  Shop_Glass: ['#9fb4b0', 0.05],
  Tree_Trunk: ['#5b4330', 0.95],
  Tree_Leaves: ['#3f6f2e', 0.95],
};
let seed = 12345;
const rnd = () => {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
};

// meshes[name][material] = { pos: [], nrm: [], uv: [], idx: [] }
const meshes = {};
function prim(group, cx, cz, mat) {
  const name = group === 'Ground' ? 'Ground' : `${group}_${Math.floor(cx / TILE)}_${Math.floor(cz / TILE)}`;
  const m = (meshes[name] ||= {});
  return (m[mat] ||= { pos: [], nrm: [], uv: [], idx: [] });
}
const W = p => [p[0] - O[0], p[1] - O[1]]; // map metres → glTF x, z
// adds a triangle list, flipping it if it does not face along n
function addTris(P, verts, tris, n, uvs) {
  const base = P.pos.length / 3;
  for (let i = 0; i < verts.length; i++) {
    P.pos.push(...verts[i]);
    P.nrm.push(...n);
    P.uv.push(...uvs[i]);
  }
  for (const [a, b, c] of tris) {
    const A = verts[a],
      B = verts[b],
      C = verts[c];
    const ux = B[0] - A[0],
      uy = B[1] - A[1],
      uz = B[2] - A[2],
      vx = C[0] - A[0],
      vy = C[1] - A[1],
      vz = C[2] - A[2];
    const d = (uy * vz - uz * vy) * n[0] + (uz * vx - ux * vz) * n[1] + (ux * vy - uy * vx) * n[2];
    if (d >= 0) P.idx.push(base + a, base + b, base + c);
    else P.idx.push(base + a, base + c, base + b);
  }
}
// horizontal polygon (with holes) at height y, facing up
function flat(group, mat, outer, holes, y) {
  outer = clean(outer);
  if (!outer) return;
  holes = holes.map(clean).filter(Boolean);
  const tri = ShapeUtils.triangulateShape(
    outer.map(p => new Vector2(p[0], p[1])),
    holes.map(h => h.map(p => new Vector2(p[0], p[1]))),
  );
  const all = [...outer, ...holes.flat()];
  const [cx, cz] = centroid(outer);
  addTris(
    prim(group, cx, cz, mat),
    all.map(p => [...W(p).slice(0, 1), y, W(p)[1]]),
    tri,
    [0, 1, 0],
    all.map(p => [p[0], p[1]]),
  );
}
// extruded footprint: walls for the outer ring and the courtyards, roof (flat, or the model from tools/roofs.mjs).
// Wall UVs: with floors ({g, f} from tools/facades.mjs) U counts window bays and V floors, else both are metres.
function extrude(group, wallMat, roofMat, outer, holes, h, y0 = 0, roof = null, floors = null, isOpen = () => false, cutsOf = () => []) {
  outer = clean(outer);
  if (!outer) return;
  holes = holes.map(clean).filter(Boolean);
  const [cx, cz] = centroid(outer);
  const P = prim(group, cx, cz, wallMat);
  const V = dy => (floors ? floorV(y0 + dy, floors) : y0 + dy);
  // V is linear on each floor band: with a taller ground floor the wall is split at its top
  const bands = floors && !y0 && floors.g !== floors.f && h > floors.g + 1e-6 ? [0, floors.g, h] : [0, h];
  for (const ring of [outer, ...holes]) {
    let u = 0;
    for (let i = 0; i < ring.length; i++) {
      const p = ring[i],
        q = ring[(i + 1) % ring.length],
        len = Math.hypot(q[0] - p[0], q[1] - p[1]),
        ul = floors ? bays(len) : len;
      // outward normal: the side whose nearby point is outside the footprint
      let nx = (q[1] - p[1]) / len,
        nz = -(q[0] - p[0]) / len;
      const mid = [(p[0] + q[0]) / 2 + nx * 0.05, (p[1] + q[1]) / 2 + nz * 0.05];
      if (inPoly(mid, outer, holes)) {
        nx = -nx;
        nz = -nz;
      }
      const a = W(p),
        b = W(q);
      // one piece of wall: from s0 to s1 metres along it, from lo to hi
      const piece = (s0, s1, lo, hi) => {
        const at = s => [a[0] + ((b[0] - a[0]) * s) / len, a[1] + ((b[1] - a[1]) * s) / len];
        const [c, d] = [at(s0), at(s1)],
          [u0, u1] = [u + (ul * s0) / len, u + (ul * s1) / len];
        addTris(
          P,
          [
            [c[0], y0 + lo, c[1]],
            [d[0], y0 + lo, d[1]],
            [d[0], y0 + hi, d[1]],
            [c[0], y0 + hi, c[1]],
          ],
          [
            [0, 1, 2],
            [0, 2, 3],
          ],
          [nx, 0, nz],
          [
            [u0, V(lo)],
            [u1, V(lo)],
            [u1, V(hi)],
            [u0, V(hi)],
          ],
        );
      };
      const cuts = cutsOf(p, q);
      for (let k = isOpen(p, q) ? 1 : 0; k + 1 < bands.length; k++) {
        if (k || !cuts.length) {
          piece(0, len, bands[k], bands[k + 1]);
          continue;
        }
        // shops one can enter: the wall goes around their fronts
        let from = 0;
        for (const [t0, t1] of cuts) {
          if (t0 > from + 1e-3) piece(from, t0, bands[k], bands[k + 1]);
          piece(t0, t1, OPEN, bands[k + 1]);
          from = t1;
        }
        if (len > from + 1e-3) piece(from, len, bands[k], bands[k + 1]);
      }
      // gables: the wall goes up to meet a pitched roof
      if (roof) {
        const pts = splitEdge(p, q, roof.pieces);
        let gu = u;
        const us = ul / len; // U per metre along this wall
        for (let k = 0; k + 1 < pts.length; k++) {
          const s0 = pts[k],
            s1 = pts[k + 1],
            z0 = roof.z(s0),
            z1 = roof.z(s1),
            sl = Math.hypot(s1[0] - s0[0], s1[1] - s0[1]);
          if (z0 > 1e-3 || z1 > 1e-3) {
            const c0 = W(s0),
              c1 = W(s1),
              top = y0 + h;
            addTris(
              P,
              [
                [c0[0], top, c0[1]],
                [c1[0], top, c1[1]],
                [c1[0], top + z1, c1[1]],
                [c0[0], top + z0, c0[1]],
              ],
              [
                [0, 1, 2],
                [0, 2, 3],
              ],
              [nx, 0, nz],
              [
                [gu, V(h)],
                [gu + sl * us, V(h)],
                [gu + sl * us, V(h + z1)],
                [gu, V(h + z0)],
              ],
            );
          }
          gu += sl * us;
        }
      }
      u += ul;
    }
  }
  if (roof) pitchedRoof(group, roofMat, outer, roof, y0 + h);
  else flat(group, roofMat, outer, holes, y0 + h);
}
// pitched roof: the footprint triangulated, cut by the roof planes, every piece lifted onto its plane
function pitchedRoof(group, mat, outer, roof, y) {
  const tri = ShapeUtils.triangulateShape(
    outer.map(p => new Vector2(p[0], p[1])),
    [],
  );
  const [cx, cz] = centroid(outer);
  const P = prim(group, cx, cz, mat);
  for (const t of tri) {
    let T = t.map(i => outer[i]);
    if (area(T) < 0) T = T.reverse();
    for (const piece of roof.pieces) {
      const poly = clipConvex(T, piece);
      if (!poly) continue;
      const verts = poly.map(p => {
        const w = W(p);
        return [w[0], y + roof.z(p), w[1]];
      });
      // the plane's upward normal (Newell's method: robust when the first vertices are almost collinear)
      let n = [0, 0, 0];
      for (let k = 0; k < verts.length; k++) {
        const a = verts[k],
          b = verts[(k + 1) % verts.length];
        n[0] += (a[1] - b[1]) * (a[2] + b[2]);
        n[1] += (a[2] - b[2]) * (a[0] + b[0]);
        n[2] += (a[0] - b[0]) * (a[1] + b[1]);
      }
      const l = Math.hypot(...n);
      if (l < 1e-9) continue; // degenerate sliver
      n = n.map(x => x / l);
      if (n[1] < 0) n = n.map(x => -x);
      const fan = [];
      for (let k = 1; k + 1 < poly.length; k++) fan.push([0, k, k + 1]);
      addTris(
        P,
        verts,
        fan,
        n,
        poly.map(p => [p[0], p[1]]),
      );
    }
  }
}
// how far a strip goes on before and after segment i, so that its joints have no gap: up to where the edges of two
// segments meet in a bend (also where one road goes on as another), by half the width at the other ends
const lineEnds = new Map(); // point -> the second point of every road that starts or ends there
for (const { pts, cls } of roads) {
  if (cls === 'V' || pts.length < 2) continue;
  for (const [end, next] of [
    [pts[0], pts[1]],
    [pts.at(-1), pts.at(-2)],
  ]) {
    const key = end.map(v => v.toFixed(2)).join();
    if (!lineEnds.has(key)) lineEnds.set(key, []);
    lineEnds.get(key).push({ pts, next });
  }
}
function joints(pts, i, half) {
  const turn = (a, b, c) => {
    const d = Math.atan2(c[1] - b[1], c[0] - b[0]) - Math.atan2(b[1] - a[1], b[0] - a[0]);
    return Math.abs(Math.atan2(Math.sin(d), Math.cos(d)));
  };
  const reach = (from, end, next) => {
    const others = next ? [next] : (lineEnds.get(end.map(v => v.toFixed(2)).join()) || []).filter(o => o.pts !== pts).map(o => o.next);
    const least = Math.min(Math.PI, ...others.map(o => turn(from, end, o)));
    return next || least < 1 ? Math.min(1, Math.tan(Math.min(least, 3) / 2)) * half + 0.01 : half;
  };
  return [reach(pts[i + 1], pts[i], pts[i - 1]), reach(pts[i], pts[i + 1], pts[i + 2])];
}
// strip along a polyline (roads, sidewalks, paths)
function ribbon(group, mat, pts, w, y) {
  for (let i = 0; i + 1 < pts.length; i++) {
    const p = pts[i],
      q = pts[i + 1],
      len = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (len < 0.01) continue;
    const nx = (-(q[1] - p[1]) / len) * (w / 2),
      nz = ((q[0] - p[0]) / len) * (w / 2);
    const [e0, e1] = joints(pts, i, w / 2),
      ux = (q[0] - p[0]) / len,
      uz = (q[1] - p[1]) / len;
    const a = W([p[0] - ux * e0, p[1] - uz * e0]),
      b = W([q[0] + ux * e1, q[1] + uz * e1]);
    const quad = [
      [a[0] + nx, y, a[1] + nz],
      [a[0] - nx, y, a[1] - nz],
      [b[0] - nx, y, b[1] - nz],
      [b[0] + nx, y, b[1] + nz],
    ];
    addTris(
      prim(group, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, mat),
      quad,
      [
        [0, 1, 2],
        [0, 2, 3],
      ],
      [0, 1, 0],
      [
        [0, 0],
        [w, 0],
        [w, len + e0 + e1],
        [0, len + e0 + e1],
      ],
    );
  }
}
// the stone edge of every road, left out where another road (or a bend of the same one) passes
function kerbs(list) {
  const CELL = 40,
    STEP = 0.5,
    LEAST = 1.5, // m: shorter pieces, between two lanes that meet, are left out
    grid = new Map();
  const segs = [];
  for (const { pts, half } of list)
    for (let i = 0; i + 1 < pts.length; i++) {
      const [p, q] = [pts[i], pts[i + 1]],
        len = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (len < 0.01) continue;
      const [e0, e1] = joints(pts, i, half);
      const s = { p, q, len, half, e0, e1, first: i === 0, last: i + 2 === pts.length, u: [(q[0] - p[0]) / len, (q[1] - p[1]) / len] };
      segs.push(s);
      for (let x = Math.floor((Math.min(p[0], q[0]) - 2 * half) / CELL); x <= (Math.max(p[0], q[0]) + 2 * half) / CELL; x++)
        for (let y = Math.floor((Math.min(p[1], q[1]) - 2 * half) / CELL); y <= (Math.max(p[1], q[1]) + 2 * half) / CELL; y++) {
          const key = x + ',' + y;
          if (!grid.has(key)) grid.set(key, []);
          grid.get(key).push(s);
        }
    }
  // on the asphalt of a segment, as ribbon() draws it
  const onRoad = (x, y, not) =>
    (grid.get(Math.floor(x / CELL) + ',' + Math.floor(y / CELL)) || []).some(s => {
      if (s === not) return false;
      const dx = x - s.p[0],
        dy = y - s.p[1],
        along = dx * s.u[0] + dy * s.u[1],
        across = Math.abs(dy * s.u[0] - dx * s.u[1]);
      return across < s.half - 0.02 && along > 0.05 - s.e0 && along < s.len + s.e1 - 0.05;
    });
  // across the kerb, from the road outwards: [distance from the edge, height]
  const PROFILE = [
    [0, 0.08],
    [0.03, 0.15],
    [0.3, 0.15],
    [0.36, 0.05],
  ];
  for (const s of segs)
    for (const side of [-1, 1]) {
      const n = [-s.u[1] * side, s.u[0] * side],
        at = (d, off) => [s.p[0] + s.u[0] * d + n[0] * (s.half + off), s.p[1] + s.u[1] * d + n[1] * (s.half + off)];
      const start = s.first ? 0 : -s.e0, // no kerb along the asphalt that goes on into the crossing
        end = s.last ? s.len : s.len + s.e1;
      const count = Math.ceil((end - start) / STEP);
      let from = null;
      for (let i = 0; i <= count + 1; i++) {
        const d = start + (i * (end - start)) / count,
          free = i <= count && !onRoad(...at(d, 0.05), s);
        if (free && from === null) from = d;
        if (free || from === null) continue;
        const to = start + ((i - 1) * (end - start)) / count;
        if (to - from >= LEAST) stone(at, n, from, to);
        from = null;
      }
    }
  function stone(at, n, from, to) {
    const middle = at((from + to) / 2, 0);
    for (let k = 0; k < 3; k++) {
      const [[a, ya], [b, yb]] = [PROFILE[k], PROFILE[k + 1]],
        wide = Math.hypot(b - a, yb - ya),
        up = [(n[0] * (ya - yb)) / wide, (b - a) / wide, (n[1] * (ya - yb)) / wide];
      const corner = (d, off, y) => {
        const p = W(at(d, off));
        return [p[0], y, p[1]];
      };
      addTris(
        prim('Sidewalks', middle[0], middle[1], 'Kerb'),
        [corner(from, a, ya), corner(from, b, yb), corner(to, b, yb), corner(to, a, ya)],
        [
          [0, 1, 2],
          [0, 2, 3],
        ],
        up,
        [
          [from, a],
          [from, b],
          [to, b],
          [to, a],
        ],
      );
    }
  }
}
function box(group, mat, c, sx, sy, sz, y0) {
  const r = [
    [c[0] - sx / 2, c[1] - sz / 2],
    [c[0] + sx / 2, c[1] - sz / 2],
    [c[0] + sx / 2, c[1] + sz / 2],
    [c[0] - sx / 2, c[1] + sz / 2],
  ];
  extrude(group, mat, mat, r, [], sy, y0);
}
function tree(c, h = 9, group = 'Trees') {
  box(group, 'Tree_Trunk', c, 0.5, h * 0.4, 0.5, 0);
  const r = h * 0.3;
  box(group, 'Tree_Leaves', c, r * 2, h * 0.65, r * 2, h * 0.35);
}

// ---------------------------------------------------------------- the city
// ground under the play area and under every road that leaves it (tram lines, long boulevards)
const G = [...DATA.clip];
for (const r of roads)
  for (const p of r.pts) {
    G[0] = Math.min(G[0], p[0]);
    G[1] = Math.min(G[1], p[1]);
    G[2] = Math.max(G[2], p[0]);
    G[3] = Math.max(G[3], p[1]);
  }
const OPENINGS = LANDMARKS.filter(l => l.opening).map(l => l.opening.map(([e, s]) => [e + O[0], s + O[1]]));
const OWN_TREES = Object.values(PLACED.props || {})
  .filter(p => p.ownTrees)
  .map(p => p.instead); // these places list the map's trees too
// a pitch or a pool that lies in an opening is part of the model too
const near = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]) < 4; // a bent pond does not hold its own centre
const inOpening = ring =>
  OPENINGS.some(
    o => (inPoly(centroid(ring), o, []) || near(centroid(ring), centroid(o))) && Math.abs(area(ring)) < 1.3 * Math.abs(area(o)),
  );
flat(
  'Ground',
  'Ground',
  [
    [G[0] - 80, G[1] - 80],
    [G[2] + 80, G[1] - 80],
    [G[2] + 80, G[3] + 80],
    [G[0] - 80, G[3] + 80],
  ],
  // open where a landmark goes below the street (ramp, sunken garden): its model has the floor
  OPENINGS,
  0,
);

// each kind at its own height, so overlapping areas (a pitch inside a park) do not flicker
const AREA_MAT = { g: ['Grass', 0.02], k: ['Parking', 0.024], r: ['Rail', 0.028], p: ['Pitch', 0.032], w: ['Water', 0.036] };
for (const a of DATA.A) {
  if (inOpening(decPoly(a[1], DATA.qb))) continue;
  const [mat, y] = AREA_MAT[a[0]] || AREA_MAT.g;
  flat(
    'Areas',
    mat,
    decPoly(a[1], DATA.qb),
    // a pond or a sunken garden of the art track stays open in the lawn round it
    [...a.slice(2).map(s => decPoly(s, DATA.qb)), ...OPENINGS.filter(o => o.every(p => inPoly(p, decPoly(a[1], DATA.qb), [])))],
    y,
  );
}

const RW = { P: 15, S: 11, T: 9, R: 7.5, V: 5, X: 8 };
// OSM's `lanes` leaves out the parked cars: a one-lane street is still wide enough for them and for a car passing
const MIN_STREET = 7.5;
const streets = []; // the roads for cars, for their kerbs
const roadReach = []; // half the road plus its sidewalk, for the facade kit's street walls
for (const r of roads) {
  let w = RW[r.cls] || 7;
  if (r.lanes > 0 && r.cls !== 'X' && r.cls !== 'V') w = Math.min(18, Math.max(RW[r.cls] * 0.6, r.lanes * 3.3 + 1.5));
  if (r.cls === 'R' || r.cls === 'T') w = Math.max(w, MIN_STREET);
  if (r.cls !== 'V') ribbon('Sidewalks', 'Sidewalk', r.pts, w + 6, 0.05);
  roadReach.push({ pts: r.pts, reach: r.cls === 'V' ? w / 2 : w / 2 + 3 });
  ribbon('Roads', r.cls === 'V' ? 'Path' : 'Asphalt', r.pts, w, 0.08);
  if (r.cls !== 'V') streets.push({ pts: r.pts, half: w / 2 });
}
kerbs(streets);

// buildings: height rule of the browser game (ground floor 4 m, then 3 m per level)
// the slab that runs along the top of a flat-roofed building: 25 cm thick, 55 cm out from the wall
function cornice(group, ring, h) {
  const [cx, cz] = centroid(ring);
  const P = prim(group, cx, cz, 'Concrete');
  const D = 0.55,
    T = 0.25;
  for (let i = 0; i < ring.length; i++) {
    const p = W(ring[i]),
      q = W(ring[(i + 1) % ring.length]),
      len = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (len < 1) continue;
    const t = [(q[0] - p[0]) / len, (q[1] - p[1]) / len];
    let n = [t[1], -t[0]];
    const m = [(ring[i][0] + ring[(i + 1) % ring.length][0]) / 2, (ring[i][1] + ring[(i + 1) % ring.length][1]) / 2];
    if (inRing([m[0] + n[0] * 0.05, m[1] + n[1] * 0.05], ring)) n = [-n[0], -n[1]];
    // a little longer than the wall, so the corners are closed
    const a = [p[0] - t[0] * D, p[1] - t[1] * D],
      b = [q[0] + t[0] * D, q[1] + t[1] * D],
      c = [b[0] + n[0] * D, b[1] + n[1] * D],
      d = [a[0] + n[0] * D, a[1] + n[1] * D],
      L = len + 2 * D;
    const quad = (v, normal, w) =>
      addTris(
        P,
        v,
        [
          [0, 1, 2],
          [0, 2, 3],
        ],
        normal,
        [
          [0, 0],
          [L, 0],
          [L, w],
          [0, w],
        ],
      );
    const at = (s, y) => [s[0], y, s[1]];
    quad([at(d, h - T), at(c, h - T), at(c, h + 0.02), at(d, h + 0.02)], [n[0], 0, n[1]], T);
    quad([at(a, h - T), at(b, h - T), at(c, h - T), at(d, h - T)], [0, -1, 0], D);
    quad([at(a, h + 0.02), at(b, h + 0.02), at(c, h + 0.02), at(d, h + 0.02)], [0, 1, 0], D);
    quad([at(a, h - T), at(d, h - T), at(d, h + 0.02), at(a, h + 0.02)], [-t[0], 0, -t[1]], T);
    quad([at(b, h - T), at(c, h - T), at(c, h + 0.02), at(b, h + 0.02)], [t[0], 0, t[1]], T);
  }
}

const heightOf = (levels, kind) => {
  let h = levels >= 3 && kind === 0 ? 4 + (levels - 1) * 3 : levels * 3;
  if (kind === 3) h = Math.min(h, 3);
  if (kind === 1) h = Math.max(h, 19);
  if (kind === 2) h = Math.max(h, 25);
  return h;
};
let nb = 0;
const roofStats = { tagged: 0, small: 0, flat: 0 };
const facadeStats = {};
const santuario = findSantuario(DATA).index;
const holds = (ring, holes, [e, s]) => inPoly([e + O[0], s + O[1]], ring, holes);
const replaced = LANDMARKS.flatMap(l =>
  (l.replaces ? (Array.isArray(l.replaces[0]) ? l.replaces : [l.replaces]) : []).map(at => ({ at, hides: l.hides, keeps: l.keepsGround })),
);
const openFronts = LANDMARKS.filter(l => l.openFront).map(l => ({
  at: l.openFront,
  ends: l.openFront.map(([e, s]) => [e + O[0], s + O[1]]),
}));
const openFrontOf = (p, q) => {
  const same = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 0.1;
  return openFronts.find(({ ends: [a, b] }) => (same(p, a) && same(q, b)) || (same(p, b) && same(q, a)));
};
const found = new Set();
const walls = []; // what draws the walls of each building
const SERVICES = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/santa_rita_services.json'), 'utf8'));
const MARKETS = SHOPS.filter(s => s[2] === 'shop=supermarket').map(s => s[4]);
const kitBuildings = []; // every building, for the facade kit layout
for (const [i, b] of DATA.B.entries()) {
  const outer = decPoly(b[2], DATA.qb),
    holes = b.slice(3).map(s => decPoly(s, DATA.qb));
  if (outer.length < 3) continue;
  const am = Math.abs(area(outer));
  let levels = b[0];
  if (!levels)
    levels = b[1] === 3 ? 1 : am < 60 ? 1 + Math.floor(rnd() * 2) : am < 220 ? 2 + Math.floor(rnd() * 4) : 5 + Math.floor(rnd() * 5);
  const gone = REMOVED.find(r => holds(outer, holes, r.at));
  if (gone) {
    found.add(gone);
    continue;
  }
  const kind = b[1],
    info = DATA.BR ? DATA.BR[i] : 0,
    small = !info && kind === 0 && levels <= 3 && am < 300,
    model = roofModel(outer, holes, info, small),
    use = DATA.BF ? DATA.BF[i] : 'u',
    type = facadeType(use, kind, levels, !!model),
    ring = clean(outer),
    // a supermarket needs a tall ground floor
    h = Math.max(heightOf(levels, kind), ring && MARKETS.some(m => inPoly(m, outer, holes)) ? 4.6 : 0);
  roofStats[model ? (info ? 'tagged' : 'small') : 'flat']++;
  facadeStats[type] = (facadeStats[type] || 0) + 1;
  const wall = facadeMaterial(type, use !== use.toLowerCase(), centroid(outer));
  // what art/placements.json replaces with a Blender model is a mesh of its own, so it can be hidden
  const model3d = replaced.find(l => holds(outer, holes, l.at));
  if (model3d) found.add(model3d);
  const group = i === santuario ? 'Santuario' : model3d ? model3d.hides : 'Buildings';
  // `keepsGround` (a facade material): the model stands on the generated ground floor, whose shops stay open
  const kept = model3d?.keeps,
    floors = floorsOf(levels, kind, h);
  if (kept && (type !== 'block' || floors.g !== 4 || model))
    throw new Error(`${model3d.hides}: keepsGround needs a flat-roofed block of 3 levels or more`);
  const isOpen = (p, q) => {
    const front = openFrontOf(p, q);
    if (front) found.add(front);
    return !!front;
  };
  walls.push(() => {
    const cuts = shopRooms.cuts.get(i) || [];
    const cutsOf = (p, q) => cutsOn(cuts, p, q);
    if (kept) {
      extrude('Buildings', kept, 'Roof', outer, holes, floors.g, 0, null, floors, isOpen, cutsOf);
      extrude(group, wall, 'Roof', outer, holes, h - floors.g, floors.g, null, floors);
    } else extrude(group, wall, model ? 'Roof_Tiles' : 'Roof', outer, holes, h, 0, model, floors, isOpen, cutsOf);
    if (ring && !model && h >= 6 && type !== 'industrial') cornice(group, ring, h);
  });
  if (ring)
    kitBuildings.push({
      index: i,
      outer: ring,
      holes: holes.map(clean).filter(Boolean),
      levels: kept ? 1 : levels,
      height: kept ? floors.g : h,
      material: kept || wall,
      block: type === 'block' && kind === 0 && (!model3d || !!kept),
      floors,
      landmark: (!!model3d && !kept) || i === santuario,
    });
  nb++;
}

// the walls are drawn when it is known where the shops one can enter are
const facades = buildFacadeLayout(kitBuildings, roadReach, SHOPS, O, W, (p, q) => !!openFrontOf(p, q));
const shopRooms = buildShops(facades.layout, kitBuildings, roads, SHOPS, O, W, SERVICES);
// the holes [from, to] in the wall p-q, metres from p
function cutsOn(cuts, p, q) {
  const same = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 0.02;
  return cuts
    .filter(c => same(c.p, p) && same(c.q, q))
    .map(c => [c.t0, c.t1])
    .sort((a, b) => a[0] - b[0]);
}
for (const draw of walls) draw();
// the rooms: floor, ceiling, walls seen from inside, glass of the front
for (const r of shopRooms.shells) {
  const at = (x, y, z) => {
    const p = W([r.corner[0] + r.right[0] * x - r.n[0] * y, r.corner[1] + r.right[1] * x - r.n[1] * y]);
    return [p[0], z, p[1]];
  };
  const [cx, cz] = [r.corner[0] + (r.right[0] * r.w) / 2, r.corner[1] + (r.right[1] * r.w) / 2];
  const face = (mat, v, normal, uv) =>
    addTris(
      prim('Shops', cx, cz, mat),
      v,
      [
        [0, 1, 2],
        [0, 2, 3],
      ],
      normal,
      uv,
    );
  const box = (a, b, c, d) => [
    [a, c],
    [b, c],
    [b, d],
    [a, d],
  ];
  const [f, c, w, d, t] = [FLOOR, CEILING, r.w, r.d, 0.25];
  const level = (mat, x0, x1, y0, y1, z, up) =>
    face(mat, [at(x0, y0, z), at(x1, y0, z), at(x1, y1, z), at(x0, y1, z)], [0, up, 0], box(x0, x1, y0, y1));
  level(r.floor, 0, w, t, d, f, 1);
  level(r.floor, r.f0 + 0.05, r.f1 - 0.05, 0, t, f, 1); // the threshold
  level('Shop_Wall_White', 0, w, t, d, c, -1);
  const across = (mat, x0, x1, y, z0, z1, way) =>
    x1 - x0 > 0.02 &&
    face(mat, [at(x0, y, z0), at(x1, y, z0), at(x1, y, z1), at(x0, y, z1)], [r.n[0] * way, 0, r.n[1] * way], box(x0, x1, z0, z1));
  const along = (x, way) =>
    face(r.wall, [at(x, t, f), at(x, d, f), at(x, d, c), at(x, t, c)], [r.right[0] * way, 0, r.right[1] * way], box(t, d, f, c));
  along(0, 1);
  along(w, -1);
  across(r.wall, 0, w, d, f, c, 1);
  across(r.wall, 0, r.f0, t, f, c, -1);
  across(r.wall, r.f1, w, t, f, c, -1);
  // the panes: two windows, what is over the door, the two leaves folded inwards
  const k = (r.f1 - r.f0) / FRONT,
    g = v => r.f0 + v * k;
  across('Shop_Glass', g(0.28), g(1.6), 0.03, 0.4, 2.78, 1);
  across('Shop_Glass', g(2.9), g(4.22), 0.03, 0.4, 2.78, 1);
  across('Shop_Glass', g(1.6), g(2.9), 0.03, 2.28, 2.78, 1);
}
for (const l of [...REMOVED, ...replaced, ...openFronts]) if (!found.has(l)) throw new Error(`No building of data/torino.json at ${l.at}`);

// landmarks: real shapes from OSM (see LANDMARKS in tools/build_map.py)
const L = DATA.L;
const tagH = (t = {}, fallback) =>
  parseFloat(t.height) || (parseInt(t['building:levels'] || '0', 10) ? heightOf(parseInt(t['building:levels'], 10), 0) : fallback);
for (const [id, o] of Object.entries(L)) {
  const t = o.tags || {};
  if (o.outer && inOpening(o.outer)) continue;
  // `replacesLandmarks` of art/placements.json: these shapes go in meshes of their own, so the art track's model can hide them
  const swap = LANDMARKS.find(l => l.replacesLandmarks?.includes(id)),
    group = swap ? swap.hides : 'Landmarks';
  if (id === 'stadium') {
    extrude('Stadio', 'Concrete', 'Roof', o.outer, o.holes || [], 28);
    if (o.pitch) flat('Landmarks', 'Pitch', o.pitch, [], 0.04);
  } else if (id === 'cauldron') box('Braciere', 'Concrete', o.pos, 4, o.h, 4, 0);
  else if (t.leisure === 'swimming_pool' && !t.building) flat('Landmarks', 'Water', o.outer, o.holes || [], 0.06);
  else if (o.buildings) {
    if (id === 'rignon') {
      flat(group, 'Grass', o.outer, o.holes || [], 0.03);
      for (const p of o.paths || []) ribbon(group, 'Path', p.pts, 3, 0.05);
      for (const r of o.treeRows || [])
        for (let i = 0; i + 1 < r.pts.length; i++) {
          const p = r.pts[i],
            q = r.pts[i + 1],
            n = Math.max(1, Math.floor(Math.hypot(q[0] - p[0], q[1] - p[1]) / 8));
          for (let k = 0; k <= n; k++) tree([p[0] + ((q[0] - p[0]) * k) / n, p[1] + ((q[1] - p[1]) * k) / n], 11, swap ? group : 'Trees');
        }
      for (const p of o.trees || []) tree(p, 9, swap ? group : 'Trees');
    }
    for (const b of o.buildings) {
      const bt = b.tags || {},
        info = bt['roof:shape']
          ? [
              bt['roof:shape'],
              parseFloat(bt['roof:height']) || 0,
              parseInt(bt['roof:levels'] || '0', 10) || 0,
              bt['roof:orientation'] || '',
            ]
          : 0,
        model = roofModel(b.outer, b.holes || [], info),
        h = tagH(bt, 7);
      extrude(
        group,
        bt['roof:shape'] === 'gabled' ? 'Facade_Historic_Ochre' : 'Facade_Block_Cream',
        model ? 'Roof_Tiles' : 'Roof',
        b.outer,
        b.holes || [],
        h,
        0,
        model,
        floorsOf(Math.max(1, Math.round(h / 3)), 1, h),
      );
    }
  } else if (o.outer) {
    const h = o.h || (o.levels ? heightOf(o.levels, 0) : tagH(t, 7)),
      villa = id === 'villaAmoretti';
    extrude(
      id === 'maratonaTower' ? 'TorreMaratona' : group,
      villa ? 'Facade_Historic_Yellow' : 'Concrete',
      villa ? 'Roof_Tiles' : 'Roof',
      o.outer,
      o.holes || [],
      h,
      0,
      null,
      villa ? floorsOf(o.levels || Math.max(1, Math.round(h / 3)), 1, h) : null,
    );
  }
}

// ---------------------------------------------------------------- glTF (binary) writer
const matNames = Object.keys(MATERIALS);
const gltf = {
  asset: { version: '2.0', generator: 'Neon Torino tools/export_gltf.mjs' },
  extras: { origin: { mapMetres: O, note: 'the origin is on the street next to piazza Santa Rita: put the Player Start here' } },
  scene: 0,
  scenes: [{ name: 'SantaRita', nodes: [] }],
  nodes: [],
  meshes: [],
  materials: matNames.map(n => {
    const [hex, rough] = MATERIALS[n];
    // glTF base colours are linear
    const lin = c => {
      c /= 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    };
    const rgb = [1, 3, 5].map(i => lin(parseInt(hex.slice(i, i + 2), 16)));
    return { name: n, pbrMetallicRoughness: { baseColorFactor: [...rgb, 1], metallicFactor: 0, roughnessFactor: rough } };
  }),
  buffers: [{ byteLength: 0 }],
  bufferViews: [],
  accessors: [],
};
const chunks = [];
let offset = 0;
function view(typed, target) {
  const buf = Buffer.from(typed.buffer, typed.byteOffset, typed.byteLength);
  const pad = (4 - (buf.length % 4)) % 4;
  gltf.bufferViews.push({ buffer: 0, byteOffset: offset, byteLength: buf.length, target });
  chunks.push(buf, Buffer.alloc(pad));
  offset += buf.length + pad;
  return gltf.bufferViews.length - 1;
}
function accessor(typed, type, target, minmax) {
  const a = { bufferView: view(typed, target), componentType: typed instanceof Uint32Array ? 5125 : 5126, count: 0, type };
  const n = { VEC3: 3, VEC2: 2, SCALAR: 1 }[type];
  a.count = typed.length / n;
  if (minmax) {
    a.min = [Infinity, Infinity, Infinity];
    a.max = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < typed.length; i += 3)
      for (let k = 0; k < 3; k++) {
        a.min[k] = Math.min(a.min[k], typed[i + k]);
        a.max[k] = Math.max(a.max[k], typed[i + k]);
      }
  }
  gltf.accessors.push(a);
  return gltf.accessors.length - 1;
}
let tris = 0;
for (const name of Object.keys(meshes).sort()) {
  const primitives = [];
  for (const [mat, P] of Object.entries(meshes[name])) {
    if (!P.idx.length) continue;
    primitives.push({
      attributes: {
        POSITION: accessor(new Float32Array(P.pos), 'VEC3', 34962, true),
        NORMAL: accessor(new Float32Array(P.nrm), 'VEC3', 34962),
        TEXCOORD_0: accessor(new Float32Array(P.uv), 'VEC2', 34962),
      },
      indices: accessor(new Uint32Array(P.idx), 'SCALAR', 34963),
      material: matNames.indexOf(mat),
    });
    tris += P.idx.length / 3;
  }
  if (!primitives.length) continue;
  gltf.meshes.push({ name, primitives });
  gltf.nodes.push({ name, mesh: gltf.meshes.length - 1 });
  gltf.scenes[0].nodes.push(gltf.nodes.length - 1);
}
gltf.buffers[0].byteLength = offset;
const bin = Buffer.concat(chunks);
let json = Buffer.from(JSON.stringify(gltf));
json = Buffer.concat([json, Buffer.alloc((4 - (json.length % 4)) % 4, 0x20)]);
const header = Buffer.alloc(12);
header.writeUInt32LE(0x46546c67, 0);
header.writeUInt32LE(2, 4);
header.writeUInt32LE(12 + 8 + json.length + 8 + bin.length, 8);
const ch = (len, type) => {
  const b = Buffer.alloc(8);
  b.writeUInt32LE(len, 0);
  b.writeUInt32LE(type, 4);
  return b;
};
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, Buffer.concat([header, ch(json.length, 0x4e4f534a), json, ch(bin.length, 0x004e4942), bin]));
console.log(
  `wrote ${path.relative(ROOT, OUT)}: ${(fs.statSync(OUT).size / 1e6).toFixed(1)} MB, ${gltf.meshes.length} meshes, ` +
    `${(tris / 1000).toFixed(0)}k triangles, ${nb} buildings + ${Object.keys(L).length} landmarks; origin at map metres ${O}; roofs: ${roofStats.tagged} from OSM tags, ${roofStats.small} small houses, ${roofStats.flat} flat; ` +
    `facades: ${Object.entries(facadeStats)
      .map(([k, n]) => `${n} ${k}`)
      .join(', ')}`,
);

if (DATA_OUT) {
  const gameplay = buildGameplayData(DATA, roads, O, W, SHOPS, p => OWN_TREES.some(r => inPoly(p, r, [])));
  fs.mkdirSync(path.dirname(DATA_OUT), { recursive: true });
  fs.writeFileSync(DATA_OUT, JSON.stringify(gameplay) + '\n');
  console.log(
    `wrote ${path.relative(ROOT, DATA_OUT)}: ${gameplay.roadGraph.nodes.length} road nodes, ${gameplay.roadGraph.edges.length} directed edges`,
  );
}

if (FACADES_OUT) {
  const { layout, stats } = facades;
  fs.mkdirSync(path.dirname(FACADES_OUT), { recursive: true });
  fs.writeFileSync(FACADES_OUT, JSON.stringify(layout) + '\n');
  console.log(
    `wrote ${path.relative(ROOT, FACADES_OUT)}: ${(fs.statSync(FACADES_OUT).size / 1e6).toFixed(1)} MB, ${stats.buildings} blocks, ` +
      `${stats.walls} walls (${stats.street} on the street, ${stats.party} party walls), ${stats.shops} shop fronts` +
      (stats.unplacedShops ? ` (${stats.unplacedShops} shops without room)` : ''),
  );
}

if (SHOPS_OUT) {
  fs.writeFileSync(SHOPS_OUT, JSON.stringify(shopRooms.file) + '\n');
  const list = shopRooms.file.shops;
  console.log(
    `wrote ${path.relative(ROOT, SHOPS_OUT)}: ${list.length} shops one can enter, ${list.filter(s => s.category === 'shop=supermarket').length} supermarkets, ` +
      `${list.reduce((n, s) => n + s.items.length, 0)} pieces of furniture (${shopRooms.closed.small} rooms too tight)`,
  );
}
