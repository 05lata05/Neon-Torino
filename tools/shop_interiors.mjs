// The shops one can enter, for unreal/import/santa_rita_shops.json and the `Shops` meshes of the city: a room behind each shop front of
// the facade kit, with the furniture usual for its category (art/tools/build_shop_kit.py), and behind every supermarket's front also in
// the buildings that have no kit. City/ShopInteriors puts the furniture; the wall behind each front is left open by tools/export_gltf.mjs.
//
// From the data: which shops there are, their names, categories and places, the footprints the rooms are cut from.
// Invented details: everything inside (size of the room within the footprint, furniture, floors, what is sold and its prices); which
// wall a supermarket opens on when its building has no kit; a building with a supermarket and one storey is at least 4.6 m tall.
// Public services (data/santa_rita_services.json, places and names from OpenStreetMap, 28 December 2026): the emergency room one wakes up
// in and the police stations one is taken to. Their rooms are invented as a whole, and so is the wall their door is in.
// Left closed on purpose: banks, post offices, doctors and the like, workshops, car dealers and undertakers.

import { randomOf } from './city_data.mjs';

export const FRONT = 4.5; // metres, SM_Shop_Front
export const OPEN = 3.36; // height of the hole in the wall, up to the sign band
export const CEILING = 3.3;
export const FLOOR = 0.08; // a little above the sidewalk (0.05)
const WALL = 0.28; // from the wall's face to the room
const BODY = 0.34; // half of a person, for the passages

// piece -> [width along its front, depth, true when the pivot is on its back edge]
export const PIECES = {
  Front: [4.5, 0.3, false],
  Shelf_Food: [1.25, 0.92, false],
  Shelf_Home: [1.25, 0.92, false],
  Wall_Food: [1.25, 0.36, true],
  Wall_Drinks: [1.25, 0.36, true],
  Wall_Pharmacy: [1.25, 0.28, true],
  Wall_Books: [1.25, 0.36, true],
  Wall_Home: [1.25, 0.36, true],
  Wall_Glasses: [1.25, 0.22, true],
  Wall_Boxes: [1.25, 0.36, true],
  Fridge: [1.25, 0.82, true],
  Freezer: [1.9, 0.9, false],
  Checkout: [0.65, 2.1, false],
  Counter: [1.9, 0.7, false],
  Bar_Counter: [3.1, 0.9, false],
  Bottle_Wall: [2.44, 0.52, true],
  Display_Bread: [1.8, 0.95, false],
  Display_Cakes: [1.8, 0.95, false],
  Display_Deli: [1.8, 0.95, false],
  Display_IceCream: [1.8, 0.95, false],
  Table_Set: [0.72, 1.64, false],
  Clothes_Rail: [1.35, 0.5, false],
  Mannequin: [0.5, 0.4, false],
  Fruit_Stand: [1.4, 0.95, false],
  Barber_Place: [1.0, 1.4, true],
  Washing_Machine: [0.7, 0.76, true],
  Window_Goods: [1.1, 0.45, false],
  Window_Pharmacy: [1.1, 0.45, false],
  Ceiling_Light: [0, 0, false],
  Waiting_Chairs: [1.8, 0.6, true],
  Hospital_Bed: [1.5, 2.1, true],
  Bed_Curtain: [0.08, 1.9, true],
  Desk: [1.5, 0.75, false],
  Cell: [2.4, 2.1, true],
  Notice_Board: [1.4, 0.08, true],
  Front_Desk: [1.9, 0.7, false],
};
export const PIECE_NAMES = Object.keys(PIECES);

// category -> [how the room is laid out, what stands in it, floor, colour of the walls, F: what one buys]
const food = (counter, wall, buys) => ['counter', { counter, wall }, 'Shop_Floor_Light', 'Shop_Wall_White', buys];
const things = (wall, buys, floor = 'Shop_Floor_Wood') => ['shelves', { wall }, floor, 'Shop_Wall_White', buys];
const bar = ['bar', {}, 'Shop_Floor_Dark', 'Shop_Wall_Ochre', 'coffee'];
const hair = ['barber', {}, 'Shop_Floor_Light', 'Shop_Wall_White', 'haircut'];
const wash = ['laundry', {}, 'Shop_Floor_Light', 'Shop_Wall_White', 'laundry'];
const clothes = ['clothes', {}, 'Shop_Floor_Wood', 'Shop_Wall_White', 'clothes'];
const market = ['market', {}, 'Shop_Floor_Light', 'Shop_Wall_White', 'groceries'];
export const KINDS = {
  hospital: ['ward', {}, 'Shop_Floor_Light', 'Shop_Wall_White', 'care'],
  police: ['station', {}, 'Shop_Floor_Light', 'Shop_Wall_Cream', 'police'],
  supermarket: market,
  convenience: market,
  grocery: market,
  frozen_food: market,
  cafe: bar,
  bar,
  pub: bar,
  coffee: bar,
  restaurant: ['restaurant', { counter: 'Counter' }, 'Shop_Floor_Dark', 'Shop_Wall_Ochre', 'meal'],
  fast_food: ['restaurant', { counter: 'Display_Deli' }, 'Shop_Floor_Light', 'Shop_Wall_Cream', 'meal'],
  pharmacy: food('Counter', 'Wall_Pharmacy', 'medicine'),
  chemist: food('Counter', 'Wall_Pharmacy', 'medicine'),
  medical_supply: food('Counter', 'Wall_Pharmacy', 'medicine'),
  herbalist: food('Counter', 'Wall_Pharmacy', 'medicine'),
  bakery: food('Display_Bread', 'Wall_Food', 'bread'),
  pasta: food('Display_Bread', 'Wall_Food', 'bread'),
  pastry: food('Display_Cakes', 'Wall_Food', 'cake'),
  confectionery: food('Display_Cakes', 'Wall_Food', 'cake'),
  chocolate: food('Display_Cakes', 'Wall_Food', 'cake'),
  ice_cream: food('Display_IceCream', 'Wall_Drinks', 'icecream'),
  butcher: food('Display_Deli', 'Wall_Drinks', 'groceries'),
  deli: food('Display_Deli', 'Wall_Drinks', 'groceries'),
  seafood: food('Display_Deli', 'Wall_Drinks', 'groceries'),
  greengrocer: food('Fruit_Stand', 'Wall_Drinks', 'fruit'),
  wine: food('Counter', 'Wall_Drinks', 'groceries'),
  hairdresser: hair,
  beauty: hair,
  laundry: wash,
  dry_cleaning: wash,
  clothes,
  second_hand: clothes,
  leather: clothes,
  tailor: clothes,
  optician: things('Wall_Glasses', 'things'),
  books: things('Wall_Books', 'book'),
  stationery: things('Wall_Books', 'book'),
  newsagent: things('Wall_Books', 'book'),
};
// the other shops sell things in boxes, or things for the house
const HOUSE = [
  'houseware',
  'variety_store',
  'cosmetics',
  'perfumery',
  'hairdresser_supply',
  'pet',
  'florist',
  'party',
  'wholesale',
  'nutrition_supplements',
];
const BOXES =
  'sports telecommunication hardware electronics computer mobile_phone photo camera printer_ink copyshop toys video_games hobby hifi paint water_sports bicycle shoe_repair kitchen curtain bed carpet bathroom_furnishing jewelry tobacco travel_agency yes'.split(
    ' ',
  );
for (const k of HOUSE) KINDS[k] = things('Wall_Home', 'things', 'Shop_Floor_Light');
for (const k of BOXES) KINDS[k] = things('Wall_Boxes', 'things');

const SERVICES = ['hospital', 'police'];
const kindOf = category => category.split('=')[1];
// widest room, deepest room wished (metres)
const WISH = {
  market: [18, 22],
  ward: [8, 13],
  station: [7.5, 9.5],
  restaurant: [8, 13],
  bar: [6.5, 11],
  clothes: [6.5, 11],
  barber: [6, 9],
  laundry: [6, 9],
  counter: [5.5, 7],
  shelves: [6, 9],
};

// ---------------------------------------------------------------- the furniture of one room
// Room: x along the wall from its left end seen from the street, y inwards from the face of the wall; `face`: where the front of a
// piece looks: 0 the street, 1 right (+x), 2 the back, 3 left. Returns { items: [[piece, x, y, face]], keepers, till: [x, y], wake: [x, y] }
// (wake: where the player finds themself, in a service)
export function furnish(layout, what, w, d, f0, f1, rnd) {
  const items = [],
    keepers = [];
  let till = null,
    wake;
  const door = (f0 + f1) / 2;
  const put = (piece, x, y, face) => items.push([piece, x, y, face]);
  const size = piece => PIECES[piece];
  // pieces side by side along a wall from y0 to y1
  const side = (left, y0, y1, piece) => {
    const [pw] = size(typeof piece === 'string' ? piece : piece[0]);
    const n = Math.floor((y1 - y0) / pw);
    for (let k = 0; k < n; k++)
      put(
        typeof piece === 'string' ? piece : piece[k % piece.length],
        left ? 0.02 : w - 0.02,
        y0 + ((y1 - y0) * (k + 0.5)) / n,
        left ? 1 : 3,
      );
  };
  const back = (x0, x1, piece) => {
    const list = typeof piece === 'string' ? [piece] : piece,
      [pw] = size(list[0]);
    const n = Math.floor((x1 - x0) / pw);
    for (let k = 0; k < n; k++) put(list[k % list.length], x0 + ((x1 - x0) * (k + 0.5)) / n, d - 0.02, 0);
  };
  const row = (x0, x1, y, piece) => {
    const [pw] = size(piece),
      n = Math.max(1, Math.floor((x1 - x0) / pw));
    for (let k = 0; k < n; k++) put(piece, x0 + pw * (k + 0.5), y, 0);
    return x0 + pw * n;
  };
  const windows = piece => {
    for (const x of [f0 + 0.92, f1 - 0.92]) if (x > 0.5 && x < w - 0.5) put(piece, x, 0.62, 0);
  };
  // counter across the room, the shopkeeper behind it, a gap on the right to go behind
  const across = (y, piece) => {
    const end = row(0.05, w - 0.75, y, piece);
    till = [end / 2 + 0.3, y - 0.95];
    keepers.push([end / 2 + 0.3, y + 0.85, 0]);
  };

  if (layout === 'market') {
    const lanes = Math.max(1, Math.min(5, Math.floor((w - 2.0) / 2.0)));
    const y0 = 3.4;
    for (let k = 0; k < lanes; k++) {
      const x = w - 0.75 - 2.0 * k;
      put('Checkout', x, y0, 0);
      if (k < 2) keepers.push([x + 0.62 > w - 0.3 ? x - 0.66 : x + 0.62, y0 + 0.55, 0]);
    }
    till = [w - 0.75 - 2.0 * (lanes - 1) - 0.85, y0 - 0.2];
    const top = y0 + 2.3,
      end = d - 2.3;
    side(true, top - 1.2, d - 0.9, ['Wall_Food', 'Wall_Food', 'Wall_Home', 'Wall_Drinks']);
    side(false, top, d - 0.9, 'Fridge');
    back(1.0, w - 1.0, w > 9 ? ['Fridge', 'Fridge', 'Fridge', 'Wall_Drinks'] : 'Wall_Drinks');
    const from = 0.4 + 1.25,
      to = w - 0.84 - 1.35;
    const rows = Math.max(0, Math.floor((to - from + 1.25) / 2.17));
    const pitch = rows > 1 ? (to - from - 0.92) / (rows - 1) : 0;
    for (let r = 0; r < rows; r++) {
      const x = rows > 1 ? from + 0.46 + r * pitch : (from + to) / 2;
      const cold = rows >= 4 && r === rows - 1;
      const piece = cold ? 'Freezer' : r % 3 === 2 ? 'Shelf_Home' : 'Shelf_Food',
        pw = size(piece)[0];
      const n = Math.floor((end - top) / pw),
        gap = n >= 7 ? Math.floor(n / 2) : -1; // long rows have a passage in the middle
      for (let k = 0; k < n; k++) if (k !== gap) put(piece, x, top + pw * (k + 0.5), 1);
    }
    if (f0 > 2) put('Fruit_Stand', f0 / 2, 1.35, 0);
    windows('Window_Goods');
  } else if (layout === 'ward') {
    // the reception on the left, chairs on the right, then the beds with a curtain between them
    put('Front_Desk', 1.35, 2.9, 1);
    keepers.push([0.55, 2.9, 1]);
    till = [2.3, 2.9];
    for (let y = 1.9; y < 4.4; y += 1.95) put('Waiting_Chairs', w - 0.02, y, 3);
    put('Notice_Board', 0.02, 1.0, 1);
    const from = 5.6,
      n = Math.max(1, Math.floor((d - 1.2 - from) / 2.0) + 1);
    for (let k = 0; k < n; k++)
      for (const left of w >= 6.2 ? [true, false] : [true]) {
        put('Hospital_Bed', left ? 0.02 : w - 0.02, from + 2.0 * k, left ? 1 : 3);
        put('Bed_Curtain', left ? 0.02 : w - 0.02, from + 2.0 * k - 1.0, left ? 1 : 3);
      }
    keepers.push([w >= 6.2 ? w / 2 + 0.5 : w - 0.8, d - 0.7, 0]);
    wake = [w >= 6.2 ? w / 2 : (w + 2.1) / 2, from + 0.6];
  } else if (layout === 'station') {
    const y = 3.8;
    across(y, 'Front_Desk');
    put('Waiting_Chairs', w - 0.02, 1.6, 3);
    put('Notice_Board', 0.02, 1.8, 1);
    put('Cell', 1.4, d - 0.02, 0);
    put('Desk', w - 1.3, y + 2.6, 0);
    keepers.push([w - 1.3, y + 3.4, 0]);
    wake = [till[0], 2.0];
  } else if (layout === 'bar') {
    const n = d > 8.6 ? 2 : 1;
    for (let k = 0; k < n; k++) {
      put('Bottle_Wall', 0.02, 2.6 + 3.12 * k, 1);
      put('Bar_Counter', 1.95, 2.6 + 3.12 * k, 1);
      keepers.push([1.0, 2.2 + 3.12 * k, 1]);
    }
    till = [2.95, 2.3];
    for (let y = 2.4; y < d - 1; y += 2.0) if (w > 5 || y > 3.3 + 3.12 * n) put('Table_Set', w - 0.55, y, 0);
    for (let y = 2.6 + 3.12 * n; y < d - 1; y += 2.0) for (let x = 0.6; x < w - 2.4; x += 1.6) put('Table_Set', x, y, 0);
    if (w > 5) put('Table_Set', w - 0.9, 0.85, 1);
  } else if (layout === 'restaurant') {
    back(0.3, w - 0.3, 'Bottle_Wall');
    const y = d - 2.0;
    across(y, what.counter);
    for (let ty = 1.9; ty < y - 2.1; ty += 2.05)
      for (let x = 0.55; x < w - 0.4; x += 1.45) if (Math.abs(x - door) > 0.95) put('Table_Set', x, ty, 0);
  } else if (layout === 'counter') {
    const y = Math.min(d - 1.55, 4.1);
    back(0.1, w - 0.1, what.wall);
    across(y, what.counter);
    side(true, 1.2, y - 0.7, what.wall);
    if (w > 4.9) side(false, 1.2, y - 0.7, what.wall);
    if (what.counter !== 'Fruit_Stand') windows(what.wall === 'Wall_Pharmacy' ? 'Window_Pharmacy' : 'Window_Goods');
  } else if (layout === 'clothes') {
    const y = d - 1.4;
    put('Counter', w / 2, y, 0);
    keepers.push([w / 2, d - 0.6, 0]);
    till = [w / 2 - 0.2, y - 0.95];
    for (let k = 1.9; k < y - 0.9; k += 1.6) {
      put('Clothes_Rail', 0.4, k, 1);
      put('Clothes_Rail', w - 0.4, k, 3);
      if (w > 5.6 && k > 2.5) put('Clothes_Rail', w / 2, k, 0);
    }
    for (const x of [f0 + 0.65, f0 + 1.2, f1 - 0.65, f1 - 1.2]) if (x > 0.3 && x < w - 0.3) put('Mannequin', x, 0.7, 0);
  } else if (layout === 'barber') {
    for (let y = 2.0; y < d - 2.2; y += 1.5) {
      put('Barber_Place', 0.02, y, 1);
      if (w > 5) put('Barber_Place', w - 0.02, y, 3);
    }
    put('Counter', w / 2, d - 1.4, 0);
    back(0.3, w - 0.3, 'Wall_Home');
    keepers.push([w / 2, d - 0.75, 0]);
    till = [w / 2 - 0.2, d - 2.35];
  } else if (layout === 'laundry') {
    side(true, 1.5, d - 2.2, 'Washing_Machine');
    if (w > 4.2) side(false, 1.5, d - 2.2, 'Washing_Machine');
    put('Counter', w / 2, d - 1.3, 0);
    keepers.push([w / 2, d - 0.55, 0]);
    till = [w / 2 - 0.2, d - 2.25];
  } else {
    const y = d - 1.7;
    side(true, 1.2, y - 0.8, what.wall);
    side(false, 1.2, y - 0.8, what.wall);
    back(0.1, w - 0.1, what.wall);
    put('Counter', w / 2, y, 0);
    keepers.push([w / 2, y + 0.8, 0]);
    till = [w / 2 - 0.2, y - 0.95];
    if (w > 4.9) for (let k = 2.6; k < y - 2.0; k += 1.3) put('Shelf_Home', w / 2, k, 1);
    windows('Window_Goods');
  }
  // lamps on the ceiling
  const cols = Math.max(1, Math.round(w / 3.2)),
    rows = Math.max(1, Math.round(d / 3.2));
  for (let i = 0; i < cols; i++) for (let k = 0; k < rows; k++) put('Ceiling_Light', (w * (i + 0.5)) / cols, (d * (k + 0.5)) / rows, 0);
  if (rnd) for (const it of items) if (it[0] === 'Table_Set') it[1] += (rnd() - 0.5) * 0.08;
  return { items, keepers, till, wake };
}

// the rectangle a piece takes on the floor: [x0, y0, x1, y1]
export function footprint([piece, x, y, face]) {
  const [pw, pd, onWall] = PIECES[piece];
  const [fx, fy] = [
    [0, -1],
    [1, 0],
    [0, 1],
    [-1, 0],
  ][face];
  const cx = onWall ? x + (fx * pd) / 2 : x,
    cy = onWall ? y + (fy * pd) / 2 : y;
  const [hx, hy] = fx ? [pd / 2, pw / 2] : [pw / 2, pd / 2];
  return [cx - hx, cy - hy, cx + hx, cy + hy];
}

// can a person walk from the door to the till?
export function reachable({ items, till }, w, d, door) {
  const S = 0.1,
    nx = Math.ceil(w / S),
    ny = Math.ceil(d / S);
  const busy = new Uint8Array(nx * ny);
  for (const it of items) {
    if (!PIECES[it[0]][0]) continue;
    const [x0, y0, x1, y1] = footprint(it);
    for (let j = 0; j < ny; j++)
      for (let i = 0; i < nx; i++) {
        const x = (i + 0.5) * S,
          y = (j + 0.5) * S;
        if (Math.hypot(Math.max(x0 - x, 0, x - x1), Math.max(y0 - y, 0, y - y1)) < BODY) busy[j * nx + i] = 1;
      }
  }
  const at = (x, y) => Math.floor(y / S) * nx + Math.floor(x / S);
  const goal = at(...till),
    queue = [at(door, 0.4)];
  if (busy[goal] || busy[queue[0]]) return false;
  busy[queue[0]] = 1;
  while (queue.length) {
    const c = queue.pop();
    if (c === goal) return true;
    const i = c % nx,
      j = (c - i) / nx;
    for (const [a, b] of [
      [i + 1, j],
      [i - 1, j],
      [i, j + 1],
      [i, j - 1],
    ])
      if (a * S > BODY && a * S < w - BODY && b >= 0 && b * S < d - BODY && !busy[b * nx + a]) {
        busy[b * nx + a] = 1;
        queue.push(b * nx + a);
      }
  }
  return false;
}

// ---------------------------------------------------------------- the whole district
const inRing = (p, r) => {
  let c = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++)
    if (r[i][1] > p[1] !== r[j][1] > p[1] && p[0] < ((r[j][0] - r[i][0]) * (p[1] - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c;
  return c;
};
const segDist = (p, a, b) => {
  const dx = b[0] - a[0],
    dy = b[1] - a[1],
    l2 = dx * dx + dy * dy;
  const t = l2 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) : 0;
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
};

// layout: of buildFacadeLayout (its shop fronts with a room behind become `D`); buildings: the same list, map metres; roads: [{ pts }];
// shops: rows of data/santa_rita_shop_signs.json. Returns { file, rooms, cuts }: cuts = holes in the walls, by building index:
// [{ p, q, t0, t1 }], metres from p along the wall p-q
export function buildShops(layout, buildings, roads, shops, origin, toLocal, services = []) {
  const byIndex = new Map(buildings.map(b => [b.index, b]));
  const fromLocal = p => [p[0] + origin[0], p[1] + origin[1]];
  const wanted = []; // { b, wall ends, normal, the front on the wall, shop }
  const taken = new Set();
  for (const lb of layout.buildings) {
    const b = byIndex.get(lb.building);
    for (const w of lb.walls)
      for (const s of w.shops || []) {
        if (w.ground[s.piece] !== 'S') continue;
        let u = 0;
        for (const c of w.ground.slice(0, s.piece)) u += layout.pieces[c].units;
        const step = layout.unit * w.scale;
        const kind = KINDS[kindOf(s.category)];
        if (kindOf(s.category) === 'supermarket') taken.add(s.osmId);
        if (kind)
          wanted.push({
            b,
            p: fromLocal(w.from),
            q: fromLocal(w.to),
            n: w.normal,
            t0: u * step,
            t1: (u + 3) * step,
            shop: s,
            kind,
            wall: w,
          });
      }
  }
  // the services, and the supermarkets whose building has no kit front: the wall towards the nearest street
  const reach = p =>
    Math.min(...roads.map(r => (r.pts.length > 1 ? r.pts.slice(1).reduce((m, q, i) => Math.min(m, segDist(p, r.pts[i], q)), 1e9) : 1e9)));
  for (const [osmId, name, category, level, point] of [...services, ...shops]) {
    if ((kindOf(category) !== 'supermarket' && !SERVICES.includes(kindOf(category))) || taken.has(osmId) || (level !== 0 && level !== null))
      continue;
    const near = buildings
      .map(b => ({
        b,
        d: inRing(point, b.outer) ? 0 : Math.min(...b.outer.map((p, i) => segDist(point, p, b.outer[(i + 1) % b.outer.length]))),
      }))
      .filter(o => o.d < 12 && !o.b.landmark && o.b.height >= 4)
      .sort((a, c) => a.d - c.d)[0];
    if (!near) continue;
    const ring = near.b.outer;
    let best = null;
    for (let i = 0; i < ring.length; i++) {
      const p = ring[i],
        q = ring[(i + 1) % ring.length],
        len = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (len < FRONT + 1) continue;
      let n = [(q[1] - p[1]) / len, -(q[0] - p[0]) / len];
      const mid = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
      if (inRing([mid[0] + n[0] * 0.05, mid[1] + n[1] * 0.05], ring)) n = [-n[0], -n[1]];
      const t = Math.max(
        0.5,
        Math.min(len - FRONT - 0.5, ((point[0] - p[0]) * (q[0] - p[0]) + (point[1] - p[1]) * (q[1] - p[1])) / len - FRONT / 2),
      );
      const at = k => [
        p[0] + ((q[0] - p[0]) * (t + FRONT / 2)) / len + n[0] * k,
        p[1] + ((q[1] - p[1]) * (t + FRONT / 2)) / len + n[1] * k,
      ];
      if ([1, 2.5, 4].some(k => buildings.some(o => o !== near.b && inRing(at(k), o.outer)))) continue;
      const cost = reach(at(3)) + 0.5 * segDist(point, p, q);
      if (!best || cost < best.cost)
        best = {
          cost,
          b: near.b,
          p,
          q,
          n,
          t0: t,
          t1: t + FRONT,
          shop: { osmId, name, category },
          kind: KINDS[kindOf(category)],
          own: true,
        };
    }
    if (best) wanted.push(best);
  }

  // the rooms: supermarkets first, they need the most; then each as deep, and as wide, as its building lets it be
  const rooms = [];
  const rect = (o, x0, x1, d) => {
    const len = Math.hypot(o.q[0] - o.p[0], o.q[1] - o.p[1]),
      u = [(o.q[0] - o.p[0]) / len, (o.q[1] - o.p[1]) / len];
    return { p: o.p, u, n: o.n, x0, x1, d, at: (x, y) => [o.p[0] + u[0] * x - o.n[0] * y, o.p[1] + u[1] * x - o.n[1] * y] };
  };
  const inside = (r, pt, m) => {
    const v = [pt[0] - r.p[0], pt[1] - r.p[1]],
      x = v[0] * r.u[0] + v[1] * r.u[1],
      y = -(v[0] * r.n[0] + v[1] * r.n[1]);
    return x > r.x0 - m && x < r.x1 + m && y > 0.05 && y < r.d + m;
  };
  const edge = (r, f) => {
    for (let x = r.x0; x <= r.x1 + 1e-6; x += (r.x1 - r.x0) / Math.ceil((r.x1 - r.x0) / 0.4))
      if (!f(r.at(x, 0.3)) || !f(r.at(x, r.d + 0.15))) return false;
    for (let y = 0.3; y < r.d + 0.15; y += 0.4) if (!f(r.at(r.x0 - 0.12, y)) || !f(r.at(r.x1 + 0.12, y))) return false;
    return true;
  };
  const fits = (o, r) =>
    edge(r, pt => inRing(pt, o.b.outer) && !o.b.holes.some(h => inRing(pt, h))) &&
    ![o.b.outer, ...o.b.holes].some(ring => ring.some(pt => inside(r, pt, -0.02))) &&
    !rooms.some(k => k.o !== o && k.o.b === o.b && (!edge(r, pt => !inside(k.r, pt, 0.1)) || !edge(k.r, pt => !inside(r, pt, 0.1))));
  const closed = { small: 0, kind: 0 };
  const rank = o => (o.kind[0] === 'ward' || o.kind[0] === 'station' ? 0 : o.kind[0] === 'market' ? 1 : 2);
  for (const o of [...wanted].sort((a, c) => rank(a) - rank(c))) {
    const deep = WISH[o.kind[0]][1];
    for (let d = deep; d >= 5.5; d -= 0.5) {
      const r = rect(o, o.t0 + 0.12, o.t1 - 0.12, d);
      if (fits(o, r)) {
        rooms.push({ o, r });
        break;
      }
    }
  }
  for (const room of [...rooms].sort((a, c) => rank(a.o) - rank(c.o))) {
    const len = Math.hypot(room.o.q[0] - room.o.p[0], room.o.q[1] - room.o.p[1]);
    // not in front of another shop's door on the same wall
    const others = wanted.filter(o => o !== room.o && o.b === room.o.b && Math.hypot(o.p[0] - room.o.p[0], o.p[1] - room.o.p[1]) < 0.01);
    for (let grew = true; grew;) {
      grew = false;
      for (const [a, b] of [
        [0.5, 0],
        [0, 0.5],
      ]) {
        const r = rect(room.o, room.r.x0 - a, room.r.x1 + b, room.r.d);
        if (r.x1 - r.x0 > WISH[room.o.kind[0]][0] || r.x0 < 0.3 || r.x1 > len - 0.3) continue;
        if (others.some(o => o.t0 < r.x1 + 0.15 && o.t1 > r.x0 - 0.15) || !fits(room.o, r)) continue;
        room.r = r;
        grew = true;
      }
    }
  }

  const r2 = v => Math.round(v * 100) / 100 + 0;
  const r4 = v => Math.round(v * 1e4) / 1e4 + 0;
  const cuts = new Map(),
    out = [],
    shells = [];
  for (const { o, r } of rooms) {
    // the left end seen from the street: looking in (-n), the right hand is (n.y, -n.x)
    const right = [o.n[1], -o.n[0]],
      same = right[0] * r.u[0] + right[1] * r.u[1] > 0;
    const w = r.x1 - r.x0,
      f0 = same ? o.t0 - r.x0 : r.x1 - o.t1,
      f1 = f0 + (o.t1 - o.t0);
    const corner = same ? r.at(r.x0, 0) : r.at(r.x1, 0);
    const [plan, what, floor, wall, buys] = o.kind;
    const room = furnish(plan, what, w, r.d, f0, f1, randomOf(`${o.shop.name} ${r2(corner[0])} ${r2(corner[1])}`));
    if (!reachable(room, w, r.d, (f0 + f1) / 2)) {
      closed.small++;
      (closed.list ||= []).push([o.shop.name, plan, r2(w), r.d]);
      continue;
    }
    if (o.wall) {
      const k = o.shop.piece;
      o.wall.ground = o.wall.ground.slice(0, k) + 'D' + o.wall.ground.slice(k + 1);
    }
    if (!cuts.has(o.b.index)) cuts.set(o.b.index, []);
    cuts.get(o.b.index).push({ p: o.p, q: o.q, t0: o.t0, t1: o.t1 });
    out.push({
      osmId: o.shop.osmId,
      name: o.shop.name,
      category: o.shop.category,
      sells: buys,
      corner: toLocal(corner).map(r2),
      right: right.map(r4),
      out: o.n.map(r4),
      size: [r2(w), r2(r.d)],
      front: [r2(f0), r2(f1)],
      ownFront: !!o.own,
      items: room.items.map(([p, x, y, f]) => [PIECE_NAMES.indexOf(p), r2(x), r2(y), f]),
      keepers: room.keepers.map(k => k.map(r2)),
      till: room.till.map(r2),
      ...(room.wake && { wake: room.wake.map(r2) }),
    });
    shells.push({ corner, right, n: o.n, w, d: r.d, f0, f1, floor, wall });
  }
  return {
    file: {
      version: 1,
      coordinates: { units: 'metres', axes: ['east', 'south'], originMapMetres: origin },
      attribution: '© OpenStreetMap contributors (ODbL)',
      floor: FLOOR,
      pieces: PIECE_NAMES.map(n => 'SM_Shop_' + n),
      shops: out,
    },
    shells,
    cuts,
    closed,
  };
}
