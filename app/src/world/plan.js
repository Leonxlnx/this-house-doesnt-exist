// Rooms as boxes and doorways as polygons, in three axes. Made from spec/house.json for the real house, or handed over by the
// synthetic world. Used for "which room is this", for seeing through doors and windows, and for blending probes in doorways.
import * as THREE from 'three';
import { boxToThree, toThree } from '../core/axes.js';

const EPS = 0.05, _p = new THREE.Vector3();
export const OUTSIDE = 'outside';
export const isExterior = (room) => !!room && (room.exterior === true || /^(ext|outside)/.test(room.id ?? '') || /^(ext|outside|site)/.test(room.level ?? ''));

/** One doorway, window or open side between two spaces (b may be OUTSIDE). */
class Portal {
  constructor({ id, a, b, points, door = null, kind = null, solid = false, open = false, rise = 0 }) {
    this.id = id; this.a = a; this.b = b; this.points = points; this.door = door; this.kind = kind; this.solid = solid; this.open = open;   // open: no wall at all (open plan)
    this.center = points.reduce((s, p) => s.add(p), new THREE.Vector3()).multiplyScalar(1 / points.length);
    this.normal = new THREE.Vector3().subVectors(points[1], points[0]).cross(new THREE.Vector3().subVectors(points[2], points[0])).normalize();
    this.radius = Math.max(...points.map((p) => p.distanceTo(this.center))); this.closed = false; this.body = null; this.home = null; this.box = new THREE.Box3().setFromPoints(points);
    // polygons that show the other side. rise: a hole in a floor with a railing around it counts up to that height, because the railing belongs to the room below
    this.faces = [points]; if (rise) { const top = points.map((p) => p.clone().setY(p.y + rise)); this.faces.push(top, ...points.map((p, i) => { const j = (i + 1) % points.length; return [p, points[j], top[j], top[i]]; })); }
  }
}

/** The six sides of a box as polygons. */
const sides = ({ min: a, max: b }) => [[0, 1, 2], [1, 2, 0], [2, 0, 1]].flatMap(([k, u, v]) => [a, b].map((e) => [[a, a], [b, a], [b, b], [a, b]].map(([p, q]) => { const c = new THREE.Vector3(); return c.setComponent(k, e.getComponent(k)).setComponent(u, p.getComponent(u)).setComponent(v, q.getComponent(v)); })));

export class Plan {
  /**
   * rooms: Map id -> {id, level, boxes: Box3[] (three axes)}; portals: list of Portal options with three points.
   * hanging: [{a, b, box}] parts of room b that hang in room a (the upper stairs in the foyer). They are in view from every side, also when no
   * doorway to b is, so b has to be drawn whenever the box is in the picture. No way through: only visibility.js looks at them.
   */
  constructor(rooms, portals, hanging = []) {
    this.rooms = rooms; this.portals = portals.map((p) => new Portal(p)); this.links = new Map(); this.hanging = hanging.map((h) => ({ ...h, faces: sides(h.box) }));
    for (const p of this.portals) for (const r of [p.a, p.b]) { if (!this.links.has(r)) this.links.set(r, []); this.links.get(r).push(p); }
    this.bounds = new THREE.Box3(); for (const r of rooms.values()) for (const b of r.boxes) this.bounds.union(b);
    // the normal of every portal points from a to b
    for (const p of this.portals) { const r = rooms.get(p.a); if (r) { const c = r.boxes.reduce((m, b) => { const d = b.distanceToPoint(p.center); return d < m.d ? { d, b } : m; }, { d: Infinity }).b.getCenter(new THREE.Vector3()); if (c.sub(p.center).dot(p.normal) > 0) p.normal.negate(); } }
  }
  /** Room id at a point, or null outdoors. margin: also accept points this far outside (inside a wall). */
  roomAt(p, margin = 0) {
    let best = null, dist = margin + 1e-6;
    for (const r of this.rooms.values()) for (const b of r.boxes) { if (b.containsPoint(p)) return r.id; if (margin) { const d = b.distanceToPoint(p); if (d < dist) { dist = d; best = r.id; } } }
    return best;
  }
  /** Is this point, near the house but in no room, outdoors? The boxes of the rooms end in the middle of the walls: beside them begins the outer half of an outside wall, unless a room follows there. */
  beside(p) {
    let near = null, dist = Infinity; for (const r of this.rooms.values()) for (const b of r.boxes) { const d = b.distanceToPoint(p); if (d < dist) { dist = d; near = b; } } if (!near) return true;
    const x = p.x - Math.min(Math.max(p.x, near.min.x), near.max.x), z = p.z - Math.min(Math.max(p.z, near.min.z), near.max.z), l = Math.hypot(x, z); return l > 1e-4 && !this.roomAt(_p.set(p.x + (x / l) * 0.5, p.y, p.z + (z / l) * 0.5));
  }
  /** The doorway a point stands in: closest portal between two rooms within reach, else null. */
  doorAt(p, room, reach = 0.55) {
    let best = null, d0 = reach;
    for (const x of this.links.get(room) ?? []) { if (x.b === OUTSIDE || x.a === OUTSIDE) continue; const d = x.box.distanceToPoint(p); if (d < d0) { d0 = d; best = x; } }
    return best;
  }
  /** Rooms next to a room, nearest doorways first, breadth first. */
  around(id) {
    const out = [], seen = new Set([id]), q = [id];
    while (q.length) { const r = q.shift(); if (r !== OUTSIDE) out.push(r); for (const p of this.links.get(r) ?? []) { const n = p.a === r ? p.b : p.a; if (!seen.has(n)) { seen.add(n); q.push(n); } } }
    return out;
  }
}

const quad = (pts) => pts.map((p) => toThree(p));

/** Plan of the real house from spec/house.json. */
export function housePlan(H) {
  const rooms = new Map(), boxes = [], portals = [], hanging = [];
  const nextFloor = { garage: 3.0, f1: H.levels.f2.floor, f2: H.levels.f3.floor, f3: 11.2 };
  const add = (id, level, x, y, z0, z1) => { let r = rooms.get(id); if (!r) rooms.set(id, (r = { id, level, boxes: [] })); r.boxes.push(boxToThree([[x[0], y[0], z0], [x[1], y[1], z1]])); boxes.push({ id, level, x, y, z0, z1 }); };
  for (const r of H.rooms) {
    const l = H.levels[r.level]; add(r.id, r.level, r.x, r.y, l.floor - 0.3, nextFloor[r.level] - 0.3);
    if (r.void_above) {            // double height hall plus stair well: one tall space up to the loft floor
      add(r.id, 'f2', r.x, r.y, nextFloor.f1 - 0.3, nextFloor.f2 - 0.3);
      // the last flight: a head above the loft floor that is still on the stairs belongs to the stair well
      if (r.void_above.x[1] < r.x[1]) add(r.id, 'shaft', [r.void_above.x[1], r.x[1]], r.y, nextFloor.f2 - 0.3, nextFloor.f2 + 1.0);
    }
  }
  const wallLines = H.walls.map((w) => ({ ...w, axis: Math.abs(w.a[0] - w.b[0]) < 1e-6 ? 'x' : 'y', at: Math.abs(w.a[0] - w.b[0]) < 1e-6 ? w.a[0] : w.a[1], lo: Math.min(...(Math.abs(w.a[0] - w.b[0]) < 1e-6 ? [w.a[1], w.b[1]] : [w.a[0], w.b[0]])), hi: Math.max(...(Math.abs(w.a[0] - w.b[0]) < 1e-6 ? [w.a[1], w.b[1]] : [w.a[0], w.b[0]])) }));
  const spaceAt = (x, y, z) => { for (const b of boxes) if (x > b.x[0] && x < b.x[1] && y > b.y[0] && y < b.y[1] && z > b.z0 && z < b.z1) return b.id; return OUTSIDE; };
  // openings in walls
  for (const o of H.openings) {
    const w = wallLines.find((q) => q.id === o.wall); if (!w) continue; const z = (o.sill + o.head) / 2, d = 0.3, along = w.axis === 'x' ? 'y' : 'x', door = /^door/.test(o.type) || o.type === 'garage_door' ? o.id : null;
    const sidesAt = (t) => (w.axis === 'x' ? [spaceAt(w.at - d, t, z), spaceAt(w.at + d, t, z)] : [spaceAt(t, w.at - d, z), spaceAt(t, w.at + d, z)]);
    // a wide opening can lead into two rooms (foyer to dining and kitchen): one portal for each, cut where the room behind changes
    const cuts = door ? [] : [...new Set(boxes.flatMap((b) => b[along]))].filter((t) => t > o.from + 0.05 && t < o.to - 0.05).sort((p, q) => p - q), parts = [];
    for (const [from, to] of [o.from, ...cuts].map((t, i) => [t, cuts[i] ?? o.to])) { const [a, b] = sidesAt((from + to) / 2), last = parts[parts.length - 1]; if (last && last.a === a && last.b === b) last.to = to; else parts.push({ a, b, from, to }); }
    const P = w.axis === 'x' ? (t, h) => [w.at, t, h] : (t, h) => [t, w.at, h], solid = o.type === 'door' || o.type === 'garage_door';
    for (const { a, b, from, to } of parts) if (a !== b) { const [f, s] = a === OUTSIDE ? [b, a] : [a, b]; portals.push({ id: o.id, a: f, b: s, points: quad([P(from, o.sill), P(to, o.sill), P(to, o.head), P(from, o.head)]), door, kind: o.type, solid }); }
  }
  // sides where two spaces touch without a wall (open plan, gallery over the foyer)
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const A = boxes[i], B = boxes[j]; if (A.id === B.id) continue; const z0 = Math.max(A.z0, B.z0) + 0.3, z1 = Math.min(A.z1, B.z1); if (z1 - z0 < 0.5) continue;
    for (const [k, o] of [['x', 'y'], ['y', 'x']]) {
      const at = Math.abs(A[k][1] - B[k][0]) < EPS ? A[k][1] : Math.abs(B[k][1] - A[k][0]) < EPS ? B[k][1] : null; if (at === null) continue;
      let free = [[Math.max(A[o][0], B[o][0]), Math.min(A[o][1], B[o][1])]]; if (free[0][1] - free[0][0] < 0.3) continue;
      const wz = (z0 + z1) / 2, level = Object.entries(H.levels).find(([n, l]) => wz > l.floor - 0.3 && wz < nextFloor[n] - 0.3 && (n !== 'garage' || A.level === 'garage' || B.level === 'garage'))?.[0];
      for (const w of wallLines) if (w.axis === k && Math.abs(w.at - at) < EPS + 0.1 && (w.level === level || (w.level === 'f1' && level === 'garage'))) free = free.flatMap(([p, q]) => [[p, Math.min(q, w.lo)], [Math.max(p, w.hi), q]].filter(([m, n]) => n - m > 0.3));
      for (const [p, q] of free) { const P = k === 'x' ? (t, h) => [at, t, h] : (t, h) => [t, at, h]; portals.push({ id: `open_${A.id}_${B.id}`, a: A.id, b: B.id, points: quad([P(p, z0), P(q, z0), P(q, z1), P(p, z1)]), open: true }); }
    }
  }
  // stairs up into the loft: the hole in the floor over the stair flights
  if (rooms.has('f1_foyer') && rooms.has('f3_loft')) { const z = nextFloor.f2 - 0.3; portals.push({ id: 'stairs_loft', a: 'f1_foyer', b: 'f3_loft', points: quad([[6.9, 0.8, z], [9.5, 0.8, z], [9.5, 4.7, z], [6.9, 4.7, z]]), open: true, rise: 1.5 }); }
  // what hangs in the stair well: the flight from the second to the third floor and the edge of the hall with its railing (both built by the hall), the cheeks of the loft
  for (const r of H.rooms) if (r.void_above) {
    const v = r.void_above, f2 = nextFloor.f1, top = nextFloor.f2, over = spaceAt((r.x[0] + r.x[1]) / 2, r.y[1] + 0.3, f2 + 1); if (!rooms.has(over) || over === r.id) continue;
    hanging.push({ a: r.id, b: over, box: boxToThree([[v.x[1] - 0.06, r.y[0], f2 - 0.06], [r.x[1], v.y[1] + 0.08, top + 1.25]]) }, { a: r.id, b: over, box: boxToThree([[r.x[0], v.y[1] - 0.34, f2 - 0.36], [v.x[1] + 0.06, r.y[1], f2 + 1.4]]) });
    if (rooms.has('f3_loft')) hanging.push({ a: r.id, b: 'f3_loft', box: boxToThree([[v.x[1], r.y[0], top - 0.1], [r.x[1], r.y[1], top + 1.3]]) });
  }
  // windows in the roof
  const slope = (y) => Math.min(6.05 + 0.8333 * (y < 5.9 ? y : 11.8 - y), 9.09);
  for (const o of H.roofOpenings ?? []) {
    const [x0, x1] = o.x, Y = o.yRange ?? [(o.sill - 6.05) / 0.8333, (o.head - 6.05) / 0.8333], f = (y) => slope(y) + 0.05; if (!rooms.has('f3_loft')) continue;
    portals.push({ id: o.id, a: 'f3_loft', b: OUTSIDE, points: quad([[x0, Y[0], f(Y[0])], [x1, Y[0], f(Y[0])], [x1, Y[1], f(Y[1])], [x0, Y[1], f(Y[1])]]) });
  }
  return new Plan(rooms, portals, hanging);
}

/** Plan from the manifest alone (rooms that house.json does not know): boxes, open where they touch. */
export function planFromManifest(list) {
  const rooms = new Map(), portals = []; for (const r of list) if (!isExterior(r)) rooms.set(r.id, { id: r.id, level: r.level, boxes: [r.aabb.clone()] });
  const ids = [...rooms.keys()];
  for (const r of list) for (const n of r.portals ?? []) {
    const other = typeof n === 'string' ? n : n.room; if (!rooms.has(r.id) || !rooms.has(other) || ids.indexOf(other) < ids.indexOf(r.id)) continue;
    const A = rooms.get(r.id).boxes[0], B = rooms.get(other).boxes[0], c = A.clone().expandByScalar(0.3).intersect(B.clone().expandByScalar(0.3)); if (c.isEmpty()) continue;
    const s = c.getSize(new THREE.Vector3()), m = c.getCenter(new THREE.Vector3()), { min: a, max: b } = c;
    const pts = s.x <= s.z ? [[m.x, a.y, a.z], [m.x, a.y, b.z], [m.x, b.y, b.z], [m.x, b.y, a.z]] : [[a.x, a.y, m.z], [b.x, a.y, m.z], [b.x, b.y, m.z], [a.x, b.y, m.z]];
    portals.push({ id: `${r.id}_${other}`, a: r.id, b: other, points: pts.map((p) => new THREE.Vector3(...p)), open: true });
  }
  for (const id of ids) { const b = rooms.get(id).boxes[0]; portals.push({ id: `${id}_out`, a: id, b: OUTSIDE, points: [[b.min.x, b.min.y, b.max.z], [b.max.x, b.min.y, b.max.z], [b.max.x, b.max.y, b.max.z], [b.min.x, b.max.y, b.max.z]].map((p) => new THREE.Vector3(...p)), open: true }); }
  return new Plan(rooms, portals);
}
