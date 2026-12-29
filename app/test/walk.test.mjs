// A robot that walks with the real person (physics/player.js) through every door, opening, stair and gap of the house as it is built (build/rooms, spec/moves, spec/tidy).
//   node app/test/walk.test.mjs                 everything, in parts of one floor each (about a minute for all)
//   node app/test/walk.test.mjs ground|up|loft|out|cupboard|small|walls   one part            --only powder   passages with this in their name
//   --slow  as on a machine with 18 pictures a second: the person moves 1.8 times as far in a step as the world does (core/loop.js, pace)
//   --scene  the rooms as they were assembled last (build/scene), before they are packed: what tonight's assembly made can be walked before anybody sees it
//   --mess 5  another untidiness than 2     --manner fast|back|side|low|full   running, backwards, sideways, crouched, or with something in the hands
//   --all   also print the walks that went well     --json file   every walk with its numbers
// Each passage is walked in both directions, straight, at 20 degrees to both sides and close to both edges of the frame (the shoulder 10 cm into it), with the door closed (one walks against it),
// half open and fully open. A door that opens towards him makes him step back and come again: closed and half open doors may take longer (35 and 45 %, 40 % when he begins between the half open leaf and the wall and has to shut it first) and push him back by 0.85 m, or by the width of a wider leaf. The key W is held and nothing is corrected, as somebody does who looks elsewhere. A walk is bad when it
//   sticks      does not come through, or stands for more than half a second (closed door 0.9 s, the big glass one 1.1 s)
//   is slow     takes longer than at 70 % of the walking speed
//   is pushed   the body goes back by more than 6 cm against the way it wants
//   climbs      a small thing on the floor lifts him by more than 7 cm: he walks over things instead of past them
//   trembles    its way across or along jumps to and fro by more than 3 mm from step to step, more than six times
// Places in Blender metres: x east, y north.
import fs from 'node:fs';
import { H, THREE, kit, room as packed, fmt } from './tumble.lib.mjs';
import { createMoves } from '../src/world/moves.js';
import { createTidy } from '../src/world/tidy.js';

const arg = (n) => { const i = process.argv.indexOf('--' + n); return i < 0 ? null : process.argv[i + 1] ?? ''; }, ALL = process.argv.includes('--all'), SLOW = process.argv.includes('--slow'), ONLY = arg('only'), MESS = arg('mess'), SCENE = process.argv.includes('--scene'), WHICH = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2].split(',') : ['cupboard', 'ground', 'out', 'up', 'loft', 'small', 'walls'];
const ROOT = new URL('../../build/', import.meta.url), read = (f) => { try { return JSON.parse(fs.readFileSync(new URL(f, ROOT))); } catch { return null; } };
const WALK = 1.4, F1 = 0, F2 = 3.4, F3 = 6.49, G0 = -0.4, YARD = -0.45;

/** ax: the way leads along x or y; at: middle of the wall; from, to: clear opening across; z: floor before and after; doors: [node, node]. deep: metres to walk before and behind. */
const CUP = { name: 'cupboard under the stairs', ax: 'y', at: 4.11, from: 8.41, to: 9.11, z: [F1, F1], doors: ['cupboard_door'], deep: [0.62, 0.36] }, CUP_NEW = { ...CUP, at: 3.81, from: 8.405, to: 9.205, deep: [0.8, 0.6] }; // the front was set back by 0.25 m on 27 Dec
const PASSAGES = {
  ground: { rooms: ['f1_foyer', 'f1_dining', 'f1_kitchen', 'f1_living', 'f1_mudhall', 'f1_powder', 'f1_laundry', 'f1_study'], list: [
    { name: 'foyer to great room', ax: 'y', at: 4.80, from: 4.75, to: 7.00, z: [F1, F1] },
    { name: 'study, both leaves', ax: 'x', at: 4.60, from: 2.02, to: 3.58, z: [F1, F1], doors: ['door_study_leaf', 'door_study_2_leaf'] },
    { name: 'study, one leaf', ax: 'x', at: 4.60, from: 2.02, to: 2.80, z: [F1, F1], doors: ['door_study_2_leaf'] },
    { name: 'living room to mudroom hall', ax: 'y', at: 4.80, from: 9.92, to: 11.08, z: [F1, F1] },
    { name: 'powder room', ax: 'y', at: 2.60, from: 10.12, to: 10.88, z: [F1, F1], doors: ['door_powder_leaf'] },
    { name: 'laundry', ax: 'y', at: 2.60, from: 12.62, to: 13.43, z: [F1, F1], doors: ['door_laundry_leaf'] }] },
  out: { rooms: ['f1_foyer', 'f1_mudhall', 'f1_dining', 'ext_house', 'ext_yard', 'garage'], list: [
    { name: 'garage, from the mudroom hall', ax: 'x', at: 16.0, from: 3.32, to: 4.18, z: [F1, G0], doors: ['door_garage_int_leaf'], deep: [1.1, 1.65] },   // the steps down are entered from the east, 1.3 m behind the door
    { name: 'garage, side door', ax: 'y', at: 8.40, from: 21.62, to: 22.48, z: [G0, YARD], doors: ['door_garage_n_leaf'] },
    { name: 'garage, big door', ax: 'y', at: 1.20, from: 17.0, to: 19.4, z: [G0, G0], doors: ['door_garage_big'], big: true },
    { name: 'front door and porch', ax: 'y', at: 0.0, from: 5.32, to: 6.28, z: [-0.03, F1], doors: ['door_front_leaf'] },
    { name: 'patio door', ax: 'y', at: 11.80, from: 7.25, to: 8.15, z: [F1, -0.03], doors: ['door_patio_leaf', 'door_patio_screen'], slide: true, parked: { door_patio_screen: 0 } }] },
  up: { rooms: ['f2_hall', 'f2_primary', 'f2_primary_bath', 'f2_closet', 'f2_hallbath', 'f2_kid', 'f2_guest', 'f2_office'], list: [
    { name: 'primary bedroom', ax: 'y', at: 6.40, from: 4.77, to: 5.50, z: [F2, F2], doors: ['door_primary_leaf'] },
    { name: 'primary bathroom', ax: 'y', at: 6.40, from: 2.02, to: 2.83, z: [F2, F2], doors: ['door_pbath_leaf'] },
    { name: 'closet', ax: 'y', at: 3.20, from: 3.42, to: 4.18, z: [F2, F2], doors: ['door_closet_leaf'] },
    { name: 'hall bathroom', ax: 'y', at: 6.40, from: 6.62, to: 7.38, z: [F2, F2], doors: ['door_hallbath_leaf'] },
    { name: 'child\'s room', ax: 'y', at: 6.40, from: 9.02, to: 9.78, z: [F2, F2], doors: ['door_kid_leaf'] },
    { name: 'guest room', ax: 'y', at: 6.40, from: 12.82, to: 13.58, z: [F2, F2], doors: ['door_guest_leaf'] },
    { name: 'office, both leaves', ax: 'y', at: 4.80, from: 10.02, to: 11.58, z: [F2, F2], doors: ['door_office_leaf', 'door_office_2_leaf'] }] },
};
/** Ways with corners, walked as a person does who looks where he goes. doors: open before. [x, y] or [x, y, floor]. */
const WAYS = {
  cupboard: { rooms: ['f1_foyer', 'f1_dining'], list: [
    { name: 'into the cupboard under the stairs and out again, door open', doors: ['cupboard_door'], pts: [[7.6, 5.6, F1], [7.75, 4.75], [8.75, 4.45], [8.85, 3.3, F1]], back: true },
    { name: 'into the cupboard, the door is closed', closed: ['cupboard_door'], pts: [[7.6, 5.6, F1], [7.75, 4.75], [8.75, 4.45], [8.85, 3.3, F1]] },
    { name: 'into the cupboard, the door is half open', half: ['cupboard_door'], pts: [[7.6, 5.6, F1], [7.75, 4.75], [8.75, 4.45], [8.85, 3.3, F1]] }] },
  loft: { rooms: ['f1_foyer', 'f1_dining', 'f2_hall', 'f3_loft'], list: [
    { name: 'stairs, ground floor to upper hall', pts: [[7.55, 5.3, F1], [7.55, 1.5], [8.8, 1.5], [8.8, 5.0, F2]], back: true },
    { name: 'stairs, upper hall to loft', pts: [[7.6, 5.3, F2], [7.6, 1.55], [8.8, 1.55], [8.8, 4.6, F3]], back: true },
    { name: 'stairs along the rail', pts: [[7.25, 5.3, F1], [7.25, 1.2], [9.1, 1.2], [9.1, 5.0, F2]], back: true }] },
};
/** Rooms where paths are looked for between all free places, and walked: the gaps between the furniture. */
const SMALL = ['f1_living', 'f1_dining', 'f1_kitchen', 'f1_study', 'f2_primary', 'f2_kid', 'f2_guest', 'f2_office', 'f3_loft', 'f1_laundry', 'f1_mudhall', 'f2_closet', 'f2_primary_bath', 'f2_hallbath', 'garage'];

const moves = read('moves.json'), tidy = read('tidy.json'), info = read('manifest.json');
const parsed = new Map();
/** Ways to go: metres a second, the key that is held, how far he is turned away from where he goes, and the keys of the legs. */
const MANNER = { walk: { v: WALK, turn: 0, y: 1 }, fast: { v: 2.6, key: 'ShiftLeft', turn: 0, y: 1 }, back: { v: 1.05, turn: Math.PI, y: -1 }, side: { v: WALK, turn: Math.PI / 2, x: 1 }, low: { v: 0.75, key: 'KeyC', turn: 0, y: 1 }, full: { v: WALK * 0.82, turn: 0, y: 1, full: 1 } }[arg('manner') ?? 'walk'];
/** A room as it was assembled: the file is read in one go and closed. */
function assembled(id) {
  const D = new URL(`scene/${id}.`, ROOT), doc = JSON.parse(fs.readFileSync(new URL(D + 'json'))), b = fs.readFileSync(new URL(D + 'bin')), mats = new Map(), read = (d) => { const p = b.buffer.slice(b.byteOffset + d.o, b.byteOffset + d.o + d.n * d.w * 4); return d.t === 'u32' ? new Uint32Array(p) : new Float32Array(p); }, mat = (n) => mats.get(n) ?? mats.set(n, Object.assign(new THREE.MeshBasicMaterial(), { name: n })).get(n), all = [], root = new THREE.Group();
  for (const n of doc.nodes) {
    const parts = n.mesh === undefined ? [] : doc.meshes[n.mesh].prims.map((p) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(read(p.pos), 3)); g.setIndex(new THREE.BufferAttribute(read(p.idx), 1)); return new THREE.Mesh(g, mat(p.mat)); });
    const o = parts.length === 1 ? parts[0] : new THREE.Group(); if (parts.length > 1) o.add(...parts); o.name = n.name; Object.assign(o.userData, n.extras); if (n.t) o.position.fromArray(n.t); if (n.q) o.quaternion.fromArray(n.q); if (n.s) o.scale.fromArray(n.s); all.push(o); (n.parent === undefined ? root : all[n.parent]).add(o);
  }
  root.updateMatrixWorld(true); return root;
}
const room = async (id) => (SCENE ? assembled(id) : packed(id));
/**
 * The rooms, but only what somebody can walk into near the places zones (boxes x0, x1, y0, y1 in Blender metres): walls and furniture there, and of the loose things those that stand on the floor or are heavy.
 * So a step costs a tenth, and many walks fit into a minute on a full machine.
 */
async function load(ids, zones, every = false) {
  const k = await kit(); if (MESS !== null) k.sys.params = new URLSearchParams(`mess=${MESS}`); const mv = createMoves(k.sys, moves ?? { rooms: {} }), T = createTidy(k.sys), box = new THREE.Box3(); if (tidy) T.use(tidy);
  const near = (n) => { box.setFromObject(n); if (box.isEmpty()) return true; return zones.some(([x0, x1, y0, y1]) => box.max.x > x0 && box.min.x < x1 && -box.min.z > y0 && -box.max.z < y1); }, hsOf = (n) => { const h = n.userData?.hs; return !h ? null : typeof h === 'string' ? JSON.parse(h) : h; };
  /** Is there a floor less than 0.4 m below the foot of it? The floors of this house. */
  const low = (y) => [G0, F1, F2, F3].some((z) => y - z < 0.4 && y - z > -0.15);
  const thin = (n) => { for (const c of [...n.children]) { const hs = hsOf(c), col = /^col_/.test(c.name) || /^col_/.test(c.userData?.name ?? ''); if (c.isMesh && !c.children.length && !col && !hs && !n.userData?.hs) { n.remove(c); continue; } if (!near(c)) { n.remove(c); continue; } if (hs?.prop) { if (!every && !low(box.min.y) && (hs.mass ?? 1) < 8) n.remove(c); continue; } if (!hs?.joint) thin(c); } };
  for (const id of ids) { if (!parsed.has(id)) parsed.set(id, await room(id)); const g = parsed.get(id).clone(true), v = SCENE ? undefined : info?.rooms.find((r) => r.id === id)?.v; g.name = id; for (const _ of mv.lay(g, { id, info: { v } })); for (const _ of T.clear(id, g, v)); g.updateMatrixWorld(true); thin(g); k.scene.add(g); g.updateMatrixWorld(true); for (const _ of k.phys.roomLoaded({ id, group: g })); }
  if (process.env.WHY) console.log('loaded', ids.length, 'cpu s', process.cpuUsage().user / 1e6, k.phys.stats());
  if (SLOW) k.sys.loop = { ...k.sys.loop, pace: 1.8, due: 1 }; k.phys.playing = true; k.phys.unsettled.clear(); k.nodes = new Map(); k.scene.traverse((n) => { for (const i of [n.userData?.id, n.name]) if (i && !k.nodes.has(i)) k.nodes.set(i, n); }); k.joint = (id) => { const n = k.nodes.get(id); return n ? k.sys.joints.of(n) : null; };
  // the physics itself and what holds coats and pictures on their nails (tumble.js), without panes and damage, which sit on top of it; and without the matrices of the picture
  const own = Object.getPrototypeOf(k.phys), fixed = own.fixed; k.fixed = () => { for (const f of k.hooks) f(H); fixed.call(k.phys, H); }; k.step = () => { k.fixed(); k.sys.time += H; k.phys.player.update(H, 1); }; for (let i = 0; i < 30; i++) k.fixed(); return k;
}
const open01 = (j, s) => { const a = j.lo / j.unit, b = j.hi / j.unit; j.set(a + (b - a) * s); };

/** Watches a walk. */
class Watch {
  constructor(p, dx, dz) { this.p = p; this.t = 0; this.still = 0; this.longest = 0; this.back = 0; this.far = 0; this.jump = 0; this.last = null; this.up = 0; this.on = ''; this.floor = p.legs.floor; this.d = new THREE.Vector3(dx, 0, dz); this.x = p.position.x; this.z = p.position.z; this.way = 0; this.slow = 9; }
  turn(dx, dz) { this.d.set(dx, 0, dz); this.far = 0; this.sum = 0; this.last = null; }
  step() {
    const { p } = this, dx = p.position.x - this.x, dz = p.position.z - this.z, along = dx * this.d.x + dz * this.d.z, across = dx * this.d.z - dz * this.d.x; this.x = p.position.x; this.z = p.position.z; this.t += H; this.sum = (this.sum ?? 0) + along; this.way += Math.hypot(dx, dz);
    const u = p.legs.under.rec, up = p.legs.floor - this.floor; this.floor = p.legs.floor; if (u?.kind === 'prop' && u.bh && up > this.up) { this.up = up; this.on = `${u.node?.userData?.id ?? u.node?.name} ${fmt(u.mass, 1)} kg, ${fmt(u.bh.y * 200, 0)} cm high`; }
    if (this.sum > this.far) this.far = this.sum; this.back = Math.max(this.back, this.far - this.sum); const v = Math.hypot(dx, dz) / H; if (this.t > 0.4) { this.slow = Math.min(this.slow, v); if (v < 0.12) { this.still += H; this.longest = Math.max(this.longest, this.still); } else this.still = 0; }
    if (this.last) { const a = across - this.last[0], b = along - this.last[1]; for (const [i, q] of [[2, a], [3, b]]) { if (Math.abs(q) > 0.003 && Math.sign(q) === -Math.sign(this.last[i] || 0) && Math.abs(this.last[i]) > 0.003) this.jump++; } this.last = [across, along, a, b]; if (process.env.TRACE) { const q = p.pass; console.log(fmt(this.t, 2), 'along', fmt(along * 1000, 1), 'across', fmt(across * 1000, 1), 'slim', fmt(q?.slim ?? 0, 1), 'side', fmt(q?.x ?? 0, 2), fmt(q?.z ?? 0, 2), q?.way.j ? 'back' : '', fmt(q?.way.home ?? 0, 1)); } } else this.last = [across, along, 0, 0];
  }
}
const rows = [], report = (row) => { rows.push(row); };
/** What the person stands against: the names of everything within 4 cm of the body. */
function against(k) {
  const RP = k.sys.RAPIER, p = k.sys.player, l = new Set(); k.phys.world.intersectionsWithShape({ x: p.position.x, y: p.position.y + (1.75 + 0.26) / 2, z: p.position.z }, { x: 0, y: 0, z: 0, w: 1 }, new RP.Capsule((1.75 - 0.26) / 2 - 0.23, 0.27), (c) => { const r = k.phys.recs.get(c.handle); if (!r || r.kind === 'player') return true; let n = r.node, s = ''; for (let m = n; m && !m.isScene; m = m.parent) if (m.userData?.id) { s = m.userData.id; break; } const t = c.translation(); l.add(`${s || n?.name || '?'} (${r.kind}${r.kind === 'prop' ? ` ${r.mass.toFixed(1)} kg` : ''} at ${fmt(t.x, 2)} ${fmt(-t.z, 2)} ${fmt(t.y, 2)})`); return true; }, undefined, ((8 << 16) | 7) >>> 0); return [...l].slice(0, 5).join(', ');
}

/** Straight through a passage. side: 1 = towards larger x or y. */
function through(k, P, side, how, state) {
  const p = k.sys.player, inp = k.sys.input, js = (P.doors ?? []).map(k.joint).filter(Boolean); for (const j of js) { j.unlock?.(); open01(j, state === 'closed' ? 0 : state === 'half' ? 0.5 : 1); } if (P.parked && state === 'open') for (const [id, v] of Object.entries(P.parked)) k.joint(id)?.set(v); for (let i = 0; i < 3; i++) k.fixed(); const was = new Map(js.map((j) => [j, j.open01])); let shut = 0;
  const wide = P.to - P.from, mid = (P.from + P.to) / 2, ang = how === 'left 20' ? 0.349 : how === 'right 20' ? -0.349 : 0, edge = how === 'low edge' ? P.from + 0.14 : how === 'high edge' ? P.to - 0.14 : null, before = P.deep?.[side > 0 ? 0 : 1] ?? 1.1, behind = P.deep?.[side > 0 ? 1 : 0] ?? 0.55;
  // the way in the plane: along (n) and across (c)
  const n = side * Math.cos(ang), c = Math.sin(ang), dir = P.ax === 'y' ? [c, n] : [n, c], zf = P.z[side > 0 ? 0 : 1]; let at = null;
  for (let d = before; d >= Math.min(0.33, before) - 1e-6; d -= 0.06) { const u = P.at - side * d, w = (edge ?? mid) - (ang ? c * d / Math.cos(ang) : 0), x = P.ax === 'y' ? w : u, y = P.ax === 'y' ? u : w, f = k.phys.raycast({ x, y: zf + 0.6, z: -y }, { x: 0, y: -1, z: 0 }, 1, { filter: (r) => r.kind === 'static' || (r.kind === 'prop' && r.mass > 7.5) }), z0 = f ? zf + 0.6 - f.distance : zf; if (P.z[0] === P.z[1] && z0 > zf + 0.06) continue; k.phys.player.teleport(new THREE.Vector3(x, z0 + 0.03, -y), Math.atan2(-dir[0], dir[1]) + MANNER.turn, 0); p.handling = MANNER.full ?? 0; inp.move.y = 0; inp.move.x = 0; for (let i = 0; i < 6; i++) k.step(); const off = Math.hypot(p.position.x - x, p.position.z + y); if (off < 0.02 && Math.abs(p.position.y - z0) < 0.12) { at = d; break; } }
  if (at === null) return { P: P.name, side, how, state, ok: true, skip: 'no room to start' };
  const w = new Watch(p, dir[0], -dir[1]); inp.move.y = MANNER.y ?? 0; inp.move.x = MANNER.x ?? 0; if (MANNER.key) inp.keys.add(MANNER.key); const need = (at + behind) / Math.cos(ang), most = need / MANNER.v * (state === 'closed' ? 5 : 3) + 1.5; let done = false;
  while (w.t < most) { k.step(); w.step(); for (const j of js) shut = Math.max(shut, was.get(j) - j.open01); const u = P.ax === 'y' ? -p.position.z : p.position.x; if ((u - P.at) * side > behind) { done = true; break; } } inp.move.y = inp.move.x = 0; if (MANNER.key) inp.keys.delete(MANNER.key);
  if (state !== 'closed' && shut > 0.3) state = state === 'open' ? 'behind the leaf' : 'half, and he had to shut it first';      // he began between the open leaf and the wall: then he shuts it and opens it again, which takes as long as at a half open one
  const ideal = need / MANNER.v + 0.17, share = ideal / w.t, bad = []; if (!done) bad.push(`sticks at ${fmt(p.position.x, 2)} ${fmt(-p.position.z, 2)} ${fmt(p.position.y, 2)} against ${against(k)}`); else { if (w.longest > (state === 'closed' ? (P.slide ? 1.1 : 0.9) : 0.5)) bad.push(`stands ${fmt(w.longest, 1)} s`); if (share < (state === 'closed' ? 0.35 : state.startsWith('half,') ? 0.4 : state === 'half' || state === 'behind the leaf' ? 0.45 : 0.7)) bad.push(`slow ${fmt(share * 100, 0)} %`); }
  if (w.back > (state === 'closed' || state.startsWith('half') || state === 'behind the leaf' ? Math.max(0.85, 0.95 * wide) : 0.06)) bad.push(`pushed back ${fmt(w.back * 100, 0)} cm`); if (w.up > 0.07) bad.push(`climbs ${fmt(w.up * 100, 0)} cm onto ${w.on}`); if (w.jump > 6) bad.push(`trembles ${w.jump}`); return { P: P.name, side, how, state, t: w.t, share: done ? share : 0, still: w.longest, back: w.back, jump: w.jump, ok: !bad.length, bad: bad.join(', ') };
}

/** Along points, looking at the next one. */
function along(k, name, pts, { speed = WALK, key = null, tag = '' } = {}) {
  const p = k.sys.player, inp = k.sys.input, [a, b] = pts; p.teleport(new THREE.Vector3(a[0], a[2] + 0.02, -a[1]), Math.atan2(-(b[0] - a[0]), b[1] - a[1]), 0); inp.move.x = inp.move.y = 0; for (let i = 0; i < 6; i++) k.step();
  let long = 0; for (let i = 1; i < pts.length; i++) long += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); const w = new Watch(p, 0, 0); inp.move.y = 1; if (key) inp.keys.add(key); let i = 1, at = 0; const most = long / speed * 3.2 + 3;
  while (w.t < most && i < pts.length) { const q = pts[i], dx = q[0] - p.position.x, dy = q[1] + p.position.z, d = Math.hypot(dx, dy); if (d < (i === pts.length - 1 ? 0.12 : 0.22)) { i++; at = w.t; continue; } const want = Math.atan2(-dx, dy); let e = want - p.yaw; e = Math.atan2(Math.sin(e), Math.cos(e)); p.yaw += Math.max(-0.07, Math.min(0.07, e)); if (Math.abs(e) > 0.02) w.turn(-Math.sin(p.yaw), -Math.cos(p.yaw)); inp.move.y = Math.abs(e) > 1 ? 0.25 : 1; k.step(); w.step(); }
  inp.move.y = 0; if (key) inp.keys.delete(key); const done = i >= pts.length, bad = []; if (!done) bad.push(`sticks at ${fmt(p.position.x, 2)} ${fmt(-p.position.z, 2)} on the way to ${pts[i][0].toFixed(2)} ${pts[i][1].toFixed(2)} against ${against(k)}`); else { if (w.longest > (tag ? 0.6 : 1.1)) bad.push(`stands ${fmt(w.longest, 1)} s`); }
  const end = pts.at(-1)[2]; if (done && end !== undefined && Math.abs(p.position.y - end) > 0.15) bad.push(`ends at height ${fmt(p.position.y, 2)} instead of ${fmt(end, 2)}`); if (w.up > 0.07) bad.push(`climbs ${fmt(w.up * 100, 0)} cm onto ${w.on}`); if (w.jump > 8) bad.push(`trembles ${w.jump}`); return { P: name, how: tag, t: w.t, share: done ? long / speed / w.t : 0, still: w.longest, back: w.back, jump: w.jump, ok: !bad.length, bad: bad.join(', ') };
}

/** As a person does who looks at a place behind the door and keeps looking at it, whatever the door does to him: 1.1 m before to 1.1 m behind. */
function aims(k, P, side, state) {
  const js = P.doors.map(k.joint).filter(Boolean); for (const j of js) { j.unlock?.(); open01(j, state === 'closed' ? 0 : 0.5); } for (let i = 0; i < 3; i++) k.fixed(); const mid = (P.from + P.to) / 2, at = (d) => (P.ax === 'y' ? [mid, P.at + side * d] : [P.at + side * d, mid]), a = P.deep?.[side > 0 ? 0 : 1] ?? 1.1, e = P.deep?.[side > 0 ? 1 : 0] ?? 1.1;
  const r = along(k, P.name, [[...at(-a), P.z[side > 0 ? 0 : 1]], at(e)]); r.side = side; r.how = 'looks at a place behind it'; r.state = state; if (r.ok && (r.share < 0.35 || r.still > 1.1)) { r.ok = false; r.bad = `slow ${fmt(r.share * 100, 0)} %, stands ${fmt(r.still, 1)} s`; } report(r);
}

const HOWS = ['straight', 'left 20', 'right 20', 'low edge', 'high edge'];
async function passages(part) {
  const S = PASSAGES[part], list = S.list.filter((P) => !ONLY || P.name.includes(ONLY)); if (!list.length) return; const k = await load(S.rooms, list.map((P) => (P.ax === 'y' ? [P.from - 1, P.to + 1, P.at - 2, P.at + 2] : [P.at - 2, P.at + 2, P.from - 1, P.to + 1])));
  for (const P of list) { const missing = (P.doors ?? []).filter((d) => !k.nodes.has(d)); if (missing.length) { report({ P: P.name, ok: true, skip: `not in the rooms: ${missing.join(', ')}` }); if (missing.length === P.doors.length && !P.big) continue; } const states = P.doors ? P.big ? ['open'] : P.slide ? ['closed', 'open'] : ['closed', 'half', 'open'] : ['free']; for (const s of states) for (const side of [1, -1]) for (const how of HOWS) report(through(k, P, side, how, s)); if (P.doors && !P.big) for (const s of ['closed', 'half']) for (const side of [1, -1]) aims(k, P, side, s); }
  if (k.problems.length) report({ P: part, ok: false, bad: k.problems[0] });
}
async function ways(part) {
  const S = WAYS[part], list = S.list.filter((P) => !ONLY || P.name.includes(ONLY)); if (!list.length) return; const k = await load(S.rooms, list.concat(part === 'cupboard' ? { pts: [[8.3, 2.1], [9.3, 5]] } : []).map(({ pts }) => [Math.min(...pts.map((q) => q[0])) - 1, Math.max(...pts.map((q) => q[0])) + 1, Math.min(...pts.map((q) => q[1])) - 1, Math.max(...pts.map((q) => q[1])) + 1]), part === 'cupboard');
  for (const P of list) { for (const [l, v] of [[P.doors, 1], [P.half, 0.5], [P.closed, 0]]) for (const j of (l ?? []).map(k.joint)) if (j) open01(j, v); report(along(k, P.name, P.pts, { tag: 'there' })); if (P.back) report(along(k, P.name, [...P.pts].reverse(), { tag: 'back' })); }
  const made = k.nodes.get('cupboard_door')?.getWorldPosition(new THREE.Vector3()), C = made && -made.z < 3.98 ? CUP_NEW : CUP;
  if (part === 'cupboard' && !k.joint('cupboard_door')) report({ P: CUP.name, ok: false, bad: 'its door is not in the room' });
  if (part === 'cupboard' && (!ONLY || CUP.name.includes(ONLY))) for (const s of ['closed', 'half', 'open']) for (const side of [1, -1]) for (const how of ['straight', 'low edge', 'high edge']) report(through(k, C, side, how, s));
}
/** Shortest ways between free places of a room, 0.15 m cells, a person of 0.40 m; every way is walked. */
async function small(id) {
  const k = await load([id], [[-99, 99, -99, 99]]), p = k.sys.player, b = new THREE.Box3().setFromObject(k.scene), R = info.rooms.find((r) => r.id === id), CELL = 0.12, seats = p.seats, z0 = { f1: F1, f2: F2, f3: F3, ga: G0 }[id.slice(0, 2)], RECT = JSON.parse(fs.readFileSync(new URL('../spec/house.json', ROOT))).rooms.find((r) => r.id === id); void b; void R; void seats;
  const [x0, x1] = RECT.x, [y0, y1] = RECT.y, nx = Math.floor((x1 - x0) / CELL), ny = Math.floor((y1 - y0) / CELL), RP = k.sys.RAPIER, cap = new RP.Capsule((1.75 - 0.3) / 2 - 0.2, 0.2), wide = new RP.Capsule((1.75 - 0.3) / 2 - 0.25, 0.25), W = k.phys.world, ask = ((8 << 16) | 7) >>> 0, NO = { x: 0, y: 0, z: 0, w: 1 }; for (const j of k.phys.list) if (/door/.test(j.feel.name)) open01(j, 1); for (let i = 0; i < 4; i++) k.fixed();
  const heavy = (c) => { const r = k.phys.recs.get(c.handle); return !!r && r.kind !== 'player' && (r.kind !== 'prop' || r.mass > 4 || (r.mass > 1.2 && r.bh && r.p1.y + 2 * r.bh.y > z0 + 0.42)); }, free = new Uint8Array(nx * ny); let ray = new RP.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: -1, z: 0 });
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { const x = x0 + (i + 0.5) * CELL, z = -(y0 + (j + 0.5) * CELL); ray.origin = { x, y: z0 + 0.3, z }; const h = W.castRay(ray, 0.6, true, undefined, ask, undefined, undefined, heavy); if (!h || Math.abs(0.3 - h.timeOfImpact) > 0.08) continue; free[i + j * nx] = W.intersectionWithShape({ x, y: z0 + (1.75 + 0.3) / 2, z }, NO, cap, undefined, ask, undefined, undefined, heavy) ? 0 : 1; }
  // the largest connected piece
  const mark = new Int32Array(nx * ny).fill(-1), groups = []; for (let s = 0; s < free.length; s++) { if (!free[s] || mark[s] >= 0) continue; const l = [s]; mark[s] = groups.length; for (let q = 0; q < l.length; q++) { const c = l[q], i = c % nx, j = (c / nx) | 0; for (const [a, d] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const u = i + a, v = j + d, t = u + v * nx; if (u < 0 || v < 0 || u >= nx || v >= ny || !free[t] || mark[t] >= 0) continue; mark[t] = groups.length; l.push(t); } } groups.push(l); } groups.sort((a, c) => c.length - a.length); const main = new Set(groups[0] ?? []);
  // far apart places where he has room to stand: farthest first
  const low = new RP.Cylinder(0.2, 0.22), lies = (c) => { const r = k.phys.recs.get(c.handle); return !!r && r.kind === 'prop' && r.mass > 0.15; };        // nobody is sent to a place where a basket stands
  const roomy = (c) => !W.intersectionWithShape({ x: x0 + ((c % nx) + 0.5) * CELL, y: z0 + 0.23, z: -(y0 + (((c / nx) | 0) + 0.5) * CELL) }, NO, low, undefined, ask, undefined, undefined, lies) && !W.intersectionWithShape({ x: x0 + ((c % nx) + 0.5) * CELL, y: z0 + (1.75 + 0.3) / 2, z: -(y0 + (((c / nx) | 0) + 0.5) * CELL) }, NO, wide, undefined, ask, undefined, undefined, heavy);
  const pick = [[...main].find(roomy)]; const dist = (from) => { const d = new Map([[from, 0]]), up = new Map(), l = [from]; for (let q = 0; q < l.length; q++) { const c = l[q], i = c % nx, j = (c / nx) | 0; for (const [a, e] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const t = i + a + (j + e) * nx; if (i + a < 0 || i + a >= nx || !main.has(t) || d.has(t) || (a && e && (!main.has(i + a + j * nx) || !main.has(i + (j + e) * nx)))) continue; d.set(t, d.get(c) + 1); up.set(t, c); l.push(t); } } return { d, up }; };
  if (pick[0] === undefined) { report({ P: `gaps in ${id}`, ok: false, bad: 'no free floor at all' }); return; } const near = new Map(); for (let n = 0; n < 9; n++) { const { d } = dist(pick.at(-1)); for (const [c, v] of d) near.set(c, Math.min(near.get(c) ?? 1e9, v)); let best = null, far = 3; for (const [c, v] of near) if (v > far && roomy(c)) { far = v; best = c; } if (best === null) break; pick.push(best); }
  const P = (c) => [x0 + ((c % nx) + 0.5) * CELL, y0 + (((c / nx) | 0) + 0.5) * CELL, z0]; const sight = (a, c) => { const [ax, ay] = P(a), [cx, cy] = P(c), n = Math.ceil(Math.hypot(cx - ax, cy - ay) / 0.05); for (let q = 0; q <= n; q++) { const i = Math.floor((ax + ((cx - ax) * q) / n - x0) / CELL), j = Math.floor((ay + ((cy - ay) * q) / n - y0) / CELL); if (!main.has(i + j * nx)) return false; } return true; };
  for (let n = 1; n < pick.length; n++) { const { up } = dist(pick[n - 1]); let c = pick[n]; const l = [c]; while (up.has(c)) l.push((c = up.get(c))); l.reverse(); const q = [l[0]]; for (let i = 0; i < l.length - 1;) { let j = l.length - 1; while (j > i + 1 && !sight(l[i], l[j])) j--; q.push(l[j]); i = j; } if (q.length < 2) continue; const pts = q.map(P); pts.at(-1).length = 2; report(along(k, `gaps in ${id}`, pts, { tag: `${pts[0].slice(0, 2).map((v) => v.toFixed(1))} to ${pts.at(-1).slice(0, 2).map((v) => v.toFixed(1))}` })); }
  if (k.problems.length) report({ P: id, ok: false, bad: k.problems[0] });
}

/**
 * Nothing gets through a wall: from free places of a room he runs against walls, corners, furniture and locked doors, and slides along them. Between two steps no wall may lie (and nobody may stand in one),
 * and whoever presses into a corner stands still there (the eye moves less than 2 mm to and fro).
 */
const HELD = ['f1_powder', 'f1_study', 'f2_kid', 'f2_closet'];
async function walls(id, runs = 24) {
  const k = await load([id], [[-99, 99, -99, 99]]), p = k.sys.player, inp = k.sys.input, z0 = { f1: F1, f2: F2, f3: F3 }[id.slice(0, 2)], { x: [x0, x1], y: [y0, y1] } = JSON.parse(fs.readFileSync(new URL('../spec/house.json', ROOT))).rooms.find((r) => r.id === id); let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (const j of k.phys.list) if (j.bh?.y > 0.7) { open01(j, 0); j.lock?.(); } for (let i = 0; i < 4; i++) k.fixed(); const still = (r) => r.kind === 'static'; let through = 0, shakes = 0, worst = 0, n = 0, where = '';
  for (let tries = 0; n < runs && tries < runs * 6; tries++) {
    const x = x0 + 0.35 + rnd() * (x1 - x0 - 0.7), y = y0 + 0.35 + rnd() * (y1 - y0 - 0.7), a = rnd() * Math.PI * 2; p.teleport(new THREE.Vector3(x, z0 + 0.03, -y), a, 0); inp.move.x = inp.move.y = 0; for (let i = 0; i < 5; i++) k.step(); if (Math.hypot(p.position.x - x, p.position.z + y) > 0.03 || Math.abs(p.position.y - z0) > 0.06) continue; n++;
    inp.move.y = 1; if (n % 2) inp.keys.add('ShiftLeft'); const last = p.position.clone(), to = new THREE.Vector3(), l = []; for (let i = 0; i < 150; i++) { if (i === 60 || i === 80) p.yaw += (rnd() - 0.5) * 1.6; k.step(); to.subVectors(p.position, last).setY(0); const d = to.length(); if (d > 1e-4 && k.phys.raycast({ x: last.x, y: last.y + 1.1, z: last.z }, to.divideScalar(d), d, { filter: still })) { through++; where = `${fmt(last.x, 2)} ${fmt(-last.z, 2)}`; } last.copy(p.position); if (i >= 126) l.push([p.position.x, p.position.z]); }
    inp.move.y = 0; inp.keys.delete('ShiftLeft'); const px = p.position.x, py = -p.position.z;
    if (Math.hypot(l.at(-1)[0] - l[0][0], l.at(-1)[1] - l[0][1]) < 0.01) { let t = 0; for (let i = 1; i < l.length; i++) t += Math.hypot(l[i][0] - l[i - 1][0], l[i][1] - l[i - 1][1]); const m = (t / (l.length - 1)) * 1000; worst = Math.max(worst, m); if (m > 2) { shakes++; if (process.env.TRACE) for (let i = 1; i < l.length; i++) console.log(fmt((l[i][0] - l[i - 1][0]) * 1000, 1), fmt((l[i][1] - l[i - 1][1]) * 1000, 1), 'slim', fmt(p.pass?.slim ?? 0, 2)); where = `${fmt(px, 2)} ${fmt(py, 2)} against ${against(k)}`; } }
  }
  report({ P: `walls of ${id}`, how: `${n} runs, still in a corner within ${fmt(worst, 2)} mm a step`, ok: n > 10 && !through && !shakes, bad: `${through} times through a wall, ${shakes} times trembling ${where}` });
}

const T0 = performance.now();
for (const part of WHICH) {
  const t = performance.now(), n = rows.length; if (PASSAGES[part]) await passages(part); else if (WAYS[part]) await ways(part); else if (part === 'walls') { for (const id of HELD) if (!ONLY || id.includes(ONLY)) await walls(id); } else for (const id of part === 'small' ? SMALL : [part]) if (!ONLY || id.includes(ONLY)) await small(id);
  const mine = rows.slice(n), groups = new Map(); for (const r of mine) { const key = `${r.P}${r.state && r.state !== 'free' ? `, ${r.state}` : ''}`; const g = groups.get(key) ?? groups.set(key, []).get(key); g.push(r); }
  console.log(`\n${part}: ${mine.filter((r) => !r.skip).length} walks, ${mine.filter((r) => !r.ok).length} bad (${fmt((performance.now() - t) / 1000, 1)} s)`);
  for (const [key, l] of groups) { const bad = l.filter((r) => !r.ok), went = l.filter((r) => r.share > 0); console.log(`  ${bad.length ? 'BAD ' : 'ok  '} ${key}: ${l.length - bad.length} of ${l.length}${went.length ? `, pace ${fmt((went.reduce((s, r) => s + r.share, 0) / went.length) * 100, 0)} % on average, slowest ${fmt(Math.min(...went.map((r) => r.share)) * 100, 0)} %` : ''}`); for (const r of ALL ? l : bad.concat(l.filter((x) => x.skip || (part === 'walls' && x.ok)))) console.log(`          ${r.side ? (r.side > 0 ? '+ ' : '- ') : ''}${r.how ?? ''}: ${r.skip ?? ((!r.ok && r.bad) || 'ok')}${r.share && ALL ? ` (${fmt(r.share * 100, 0)} %, still ${fmt(r.still, 1)}, back ${fmt(r.back * 100, 0)}, jumps ${r.jump})` : ''}`); }
}
const file = arg('json'); if (file) fs.writeFileSync(file, JSON.stringify(rows)); const bad = rows.filter((r) => !r.ok).length; console.log(`\n${rows.filter((r) => !r.skip).length} walks, ${bad} bad, ${fmt((performance.now() - T0) / 1000, 0)} s`); process.exit(bad ? 1 : 0);
