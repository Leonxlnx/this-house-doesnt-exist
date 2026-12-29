// Small accidents of a normal day, for physics/damage.js: a mug without its handle, the vase under the dried flowers, candle wax without its glass, plastic jugs and tubs that split and glug
// out, a toy house of bricks that comes apart, magazines that lose a page. (D, b, st) as in damage_food.js. Added in the review of 25 Dec.
import * as THREE from 'three';
import { cell, look } from './damage_draw.js';
import { Shape, capOf, divide, geometryOf, islandsOf, pickOf } from './damage_shape.js';
import { LIQUID, holds } from './damage_vessel.js';
import { rng } from '../physics/fracture.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _v = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
const nameOf = (r) => `${r.hs?.name ?? ''} ${r.node.userData?.asset ?? ''}`.replace(/_/g, ' ').toLowerCase();
/** The same for one thing every time, different from its neighbour: 0..1. */
const own = (r, k = 1) => rng(r.id * 13 + k)();

// ------------------------------------------------------------------------------------------------ a mug loses its handle
/**
 * Almost hard enough to break the mug: the handle goes first, it is thin and sits on two stumps. Everything outside the round wall is the handle. -> false when this thing has none.
 * The body keeps its rim, what is in it stays in it. The collider of the handle stays where it was (3 cm of air).
 */
export function handleOff(D, b, st) {
  const { r } = b, h = r.bh, k = h.x > h.z ? 0 : 2, o = 2 - k, R = Math.min(h.x, h.z), wide = h.getComponent(k); if (st.bare || wide < R * 1.12 || wide > R * 1.9 || h.y < 0.024 || h.y > 0.085) return false;
  const pts = (st.shape ?? new Shape(D.sys, r.node)).points(1600), co = r.bc.getComponent(o), mid = (q) => r.bc.getComponent(k) - q * (wide - R), round = (q) => { const seen = new Set(); for (let i = 0; i < pts.length; i += 3) { const x = pts[i + k] - mid(q), z = pts[i + o] - co, d = Math.hypot(x, z); if (d < R * 1.02 && d > R * 0.7) seen.add(Math.floor((Math.atan2(z, x) / 6.2832 + 0.5) * 20)); } return seen.size; },          // the wall goes all the way round its own middle, a handle never does (points alone lie: a fine handle has more of them than the wall)
    s = round(1) >= round(-1) ? 1 : -1, ck = mid(s);
  const { at } = D.local(r, b); if ((at.getComponent(k) - ck) * s < R * 0.6 && D.rand() > 0.3) return false;                      // hit on the other side: the edge chips instead
  const out = new THREE.Vector3().setComponent(k, s), fn = (x, y, z) => R * 1.02 - Math.hypot((k ? z : x) - ck, (k ? x : z) - co), shape = D.shape(r, st), near = r.bc.clone().setComponent(k, ck + s * R).setComponent(o, co); shape.prepare(near, h.y * 1.1, 0.0035, 9000);
  const list = []; let cut = 0; for (const q of shape.soups()) { const x = divide(q, fn); if (!x.gone.d.length) continue; cut += x.loops.length; list.push({ geometry: geometryOf(x.gone), material: D.matOf(q.part.mesh) }); const g = capOf(x.loops, -1, out.clone().negate(), cell('clay'), { size: 0.02, jag: 0.0014, rand: D.rand }); if (g) list.push({ geometry: g, material: look('bits') }); }
  if (!list.length || cut < 2) { for (const x of list) x.geometry.dispose(); return false; }                                    // two stumps, or it is no handle
  const loops = shape.cut(fn); shape.draw(); st.bare = true; D.undo(() => { st.bare = false; }); const g = loops && capOf(loops, 1, out, cell('clay'), { size: 0.02, jag: 0.0014, rand: D.rand }); if (g) { const m = new THREE.Mesh(g, look('bits')); m.name = 'damage_skin'; m.userData.dmgSkin = true; m.userData.castShadow = false; m.raycast = () => {}; D.hang(r, m); D.undo(() => D.drop(m)); }
  const pose = D.pose(r), dir = out.applyQuaternion(pose.q); D.part(list, pose, { mass: r.mass * 0.09, mat: 'ceramic', name: 'handle of a mug', kick: dir.clone().multiplyScalar(0.6).addScaledVector(UP, 0.3), spin: 9 }); D.weigh(r, r.mass * 0.91);
  D.debris.emit({ kind: 'clay', n: 5, at: b.at, speed: 0.7, area: 0.008 }); D.sound('ceramic_chip', b.at, 0.28); D.tell(r, b, 'handle off'); return true;
}

// ------------------------------------------------------------------------------------------------ what is in it stays whole
/** [shell, inside] of a thing as lists of {geometry, material}: by the material, or, when everything was joined to one mesh, by its closed bodies: the largest one that reaches the bottom is the vessel. */
export function apart(D, r, isShell) {
  const soups = new Shape(D.sys, r.node).soups(), shell = [], inside = [], box = new THREE.Box3(), bare = (q) => ({ geometry: geometryOf(q), material: D.matOf(q.part.mesh) }), mark = (q) => `${D.matOf(q.part.mesh)?.name ?? ''} ${q.part.mesh.hsRec?.name ?? ''}`.toLowerCase();
  const byName = soups.map((q) => isShell.test(mark(q))); if (byName.includes(true) && byName.includes(false)) { soups.forEach((q, i) => (byName[i] ? shell : inside).push(bare(q))); return [shell, inside]; }
  const all = soups.flatMap((q) => islandsOf(q).map((i) => ({ q, ...i }))), size = new THREE.Vector3(); for (const i of all) box.union(i.box); let best = null, most = 0; for (const i of all) { i.box.getSize(size); const v = size.x * size.y * size.z; if (i.box.min.y < box.min.y + 0.012 && v > most) { most = v; best = i; } } if (!best || all.length < 2) return [[], []];
  for (const q of soups) { const mine = all.filter((i) => i.q === q), rest = mine.filter((i) => i !== best).flatMap((i) => i.at), g = (at) => ({ geometry: geometryOf(pickOf(q, at)), material: D.matOf(q.part.mesh) }); if (mine.includes(best)) shell.push(g(best.at)); if (rest.length) inside.push(g(rest)); } return [shell, inside];
}
/** A vase with flowers, a candle in a glass: the vessel breaks, the flowers lie there as a bunch, the wax as a puck with its wick. */
export function holder(D, b, st, sure = false) {
  const { r } = b, wax = st.kind === 'waxjar', limit = (r.hs.strength ?? st.row.limit) * (0.88 + 0.24 * own(r)); if (b.dv < limit && !sure) return; const node = r.node, pose = D.pose(r), [shell, inside] = apart(D, r, wax ? /glass/ : /ceramic|glaze|clay|stoneware|porcelain|terracotta|glass|vase/);
  if (!shell.length || !inside.length) { r.breakable = true; D.phys.breakNode(node, b.at, b.J || r.mass * b.dv); return; }
  const fresh = !wax && !/dried|silk|pampas|wheat|cotton|branch/.test(nameOf(r)), mass = r.mass, hull = mass * (wax ? 0.5 : 0.86); D.consume(r); const vessel = D.part(shell, pose, { mass: hull, mat: r.mat, name: wax ? 'candle glass' : 'broken vase', big: true, spin: 0 });
  D.part(inside, pose, { mass: mass - hull, mat: wax ? 'plastic' : 'food_soft', name: wax ? 'candle without its glass' : 'flowers', big: true, spin: 1.5 }); if (vessel) D.phys.breakNode(vessel.node, b.at, Math.max(b.J, hull * b.dv)); if (fresh) { D.spill(b.at, 0.35, 'water', vessel?.node ?? null); D.sound('water_spill', b.at, 0.6); } D.tell(r, b, wax ? 'candle glass broken' : 'vase broken');
}

// ------------------------------------------------------------------------------------------------ plastic jugs, tubs, squeeze bottles
const SQUEEZE = /ketchup|mustard|mayo|honey|ranch|dressing|shampoo|conditioner|soap|lotion|syrup/;
/**
 * Thin plastic gives way and comes back; only the corner stays bent. A full gallon jug splits when it falls from about a metre onto oak (4.7 J per kg), a yogurt cup too (its foil comes off); squeeze bottles stand
 * three times as much, then the cap jumps open. Thin liquids run out of the split at 0.05 to 0.15 l/s with gulps of air, as long as the split lies below what is left; yogurt falls out in one go.
 */
export function jug(D, b, st) {
  const { r, E } = b, row = st.row, { at, dir } = D.local(r, b), R = Math.min(r.bh.x, r.bh.y, r.bh.z), depth = Math.min(E / row.force, R * 0.35);
  if (depth > 0.0015) { const shape = D.shape(r, st), a = clamp(1.6 * Math.sqrt(2 * R * depth), 0.010, R * 1.1); shape.prepare(at, a * 1.2, a * 0.22, 5000); const dent = shape.press(at, dir, depth, a, { reach: R }); shape.draw(); D.recover(shape, dent, 0.22, 0.35); D.sound('pocket_drop', b.at, clamp(0.12 + E * 0.03, 0.12, 0.6), 1.15); D.tell(r, b, 'plastic dent'); }
  const name = nameOf(r), I = holds(name); if (st.open || r.hs.empty || r.mass < 0.06 || !I?.liquid) return; const tough = SQUEEZE.test(name), need = row.tough * r.mass ** 0.9 * (tough ? 3 : 1) * (0.8 + 0.4 * own(r)); if (E < need) return;
  st.open = true; D.undo(() => { st.open = false; }); const net = r.mass * 0.93, thick = (LIQUID[I.liquid]?.nu ?? 1) > 300; D.tell(r, b, 'split'); D.sound('pocket_drop', b.at, 0.8, 0.8);
  if (thick || tough) { const kg = net * (tough ? 0.12 + 0.2 * D.rand() : 0.55 + 0.3 * D.rand()); D.spill(b.at, kg, I.liquid, r.node); D.sound('water_spill', b.at, 0.35, 0.65); D.weigh(r, r.mass - kg); if (/yogurt cup|yogurt$/.test(`${r.hs.name ?? ''}`.toLowerCase())) D.sheets.emit({ at: b.at.clone().addScaledVector(UP, 0.02), size: [0.066, 0.066], cell: 'steel' }); return; }
  D.sys.fx?.splash?.({ at: b.at.clone(), normal: UP, speed: 1.4, count: 12, liquid: D.sys.fx.liquidOf?.(LIQUID[I.liquid] ?? I.liquid) }); glug(D, r, st, at, net * (0.6 + 0.3 * D.rand()), I.liquid, clamp(0.035 + net * 0.03, 0.04, 0.15));
}
/** kg run out of the hole at `at` (frame of the thing) at `rate` l/s, slower and slower, in gulps. Stops when the hole comes to lie on top. */
export function glug(D, r, st, at, kg, liquid, rate) {
  let left = kg, t = 0, last = 0, beat = 0, dry = 0; const phase = D.rand() * 6; D.flex.add((dt) => {
    if (!r.body || st.gone || r.broken || !st.open) return false; t += dt; const w = at.clone().applyQuaternion(r.q1).add(r.p1), high = w.y - (r.p1.y + _v.copy(r.bc).applyQuaternion(r.q1).y), half = Math.max(0.01, Math.min(r.bh.x, r.bh.y, r.bh.z)); if (high > half * 0.55) return (dry += dt) < 60; if ((last += dt) < 0.12) return true;
    const out = Math.min(left, rate * last * Math.sqrt(left / kg + 0.02) * (0.65 + 0.35 * Math.sin(t * 8 + phase))); last = 0; left -= out; if (!D.spill(w, out, liquid, r.node)) return false; if (t > beat) { beat = t + 0.45 + 0.5 * D.rand(); D.sound('glug', w, clamp(0.5 * Math.sqrt(left / kg), 0.08, 0.5), 0.85 + 0.3 * D.rand()); D.weigh(r, Math.max(0.03, r.mass - (st.owed ?? 0) - out)); st.owed = 0; } else st.owed = (st.owed ?? 0) + out; if (left > kg * 0.04) return true; D.weigh(r, Math.max(0.03, r.mass - (st.owed ?? 0))); st.owed = 0; return false;
  });
}

// ------------------------------------------------------------------------------------------------ toy bricks
/**
 * A house or a bridge of toy bricks: from table height onto oak a corner comes off, from 1.5 m it lies there in five or six lumps and a dozen single bricks. Every closed body of the mesh is a brick,
 * a stud belongs to the brick under it. The single ones are real bricks afterwards: they click onto others again (behaviour use_brick).
 */
export function bricks(D, b, st) {
  const { r, E } = b, row = st.row; if (E < row.open) return; const soups = (st.shape ?? new Shape(D.sys, r.node)).soups(), { at } = D.local(r, b), size = new THREE.Vector3(), all = [];
  for (const q of soups) for (const i of islandsOf(q)) { i.box.getSize(size); const l = [size.x, size.y, size.z].sort((x, y) => x - y); all.push({ q, tris: i.at, box: i.box, c: i.box.getCenter(new THREE.Vector3()), vol: Math.max(size.x * size.y * size.z, 1e-12), stud: l[0] < 0.0024 && l[2] < 0.0056, own: null, group: -1 }); }
  const big = all.filter((e) => !e.stud).sort((x, y) => y.vol - x.vol), list = []; for (const e of big) { const o = list.find((x) => _t.copy(x.box).expandByScalar(0.0003).containsBox(e.box)); if (o) e.own = o; else list.push(e); } if (list.length < 4 || list.length > 400) return;                     // tubes inside of a brick go with it
  for (const e of all) if (e.stud) { let best = 0.004; for (const x of list) { const d = x.box.distanceToPoint(e.c); if (d < best) { best = d; e.own = x; } } }
  const k = clamp(E / row.open, 1, 8), singles = Math.min(12, Math.round(1 + 1.4 * k), Math.floor(list.length / 3)), lumps = Math.min(6, 1 + Math.round(k * 0.8)), pose = D.pose(r), rand = D.rand; list.sort((x, y) => x.c.distanceTo(at) * (0.7 + 0.6 * own2(x)) - y.c.distanceTo(at) * (0.7 + 0.6 * own2(y))); let groups = 0;
  for (let i = 0; i < singles; i++) list[i].group = groups++; const rest = list.slice(singles), from = groups, reach = (x, y) => _t.copy(x.box).expandByScalar(0.0004).intersectsBox(y.box); for (let i = 0; i < lumps && i < rest.length; i++) { const free = rest.filter((x) => x.group < 0); if (!free.length) break; free[Math.floor(rand() * free.length)].group = groups++; }
  for (let grew = true; grew;) { grew = false; for (const x of rest) if (x.group < 0) { const y = rest.filter((o) => o.group >= from && reach(x, o)); if (y.length) { x.group = y[Math.floor(rand() * y.length)].group; grew = true; } } } for (const x of rest) if (x.group < 0) x.group = groups++;                  // what hangs on nothing is alone
  const total = list.reduce((a, x) => a + x.vol, 0), mid = r.bc.clone(), mass = r.mass; D.consume(r);
  for (let g = 0; g < groups; g++) {
    const mine = list.filter((x) => x.group === g); if (!mine.length) continue; const parts = all.filter((e) => mine.includes(e) || mine.includes(e.own)), out = []; for (const q of soups) { const tris = parts.filter((e) => e.q === q).flatMap((e) => e.tris); if (tris.length) out.push({ geometry: geometryOf(pickOf(q, tris)), material: D.matOf(q.part.mesh) }); }
    const c = mine.reduce((a, x) => a.add(x.c), new THREE.Vector3()).multiplyScalar(1 / mine.length).sub(mid), one = mine.length === 1; if (c.lengthSq() > 1e-9) c.normalize(); c.applyQuaternion(pose.q).multiplyScalar((one ? 0.5 : 0.22) + b.dv * 0.10).addScaledVector(UP, one ? 0.35 : 0.1);
    D.part(out, pose, { mass: Math.max(0.0004, (mass * mine.reduce((a, x) => a + x.vol, 0)) / total), mat: 'plastic', name: one ? 'brick' : 'bricks', kick: c, spin: one ? 14 : 4, big: !one, more: one ? { friction: 0.32, behavior: ['use_target', 'use_brick'] } : null });
  }
  D.sound('ice_drop', b.at, clamp(0.4 + 0.08 * k, 0.4, 1), 1.25); D.after(0.09, () => D.sound('ice_drop', b.at, 0.35, 1.5)); D.tell(r, b, 'bricks apart');
}
const _t = new THREE.Box3(), own2 = (x) => Math.abs(Math.sin(x.c.x * 9731 + x.c.y * 5171 + x.c.z * 7717));
export function bricksHand(D, r, st, dir) { bricks(D, { r, at: r.p1.clone(), n: dir.clone(), dv: 0.8, E: st.row.open * 2.2 }, st); }

// ------------------------------------------------------------------------------------------------ magazines, newspapers
/** A corner folds over when it lands on it (0.6 J). A newspaper that was thrown slides apart: one or two sheets lie next to it. */
export function leaves(D, b, st) {
  const { r, E } = b, row = st.row, { at, dir } = D.local(r, b), flat = Math.max(Math.abs(dir.x), Math.abs(dir.y), Math.abs(dir.z)) > 0.97, depth = clamp(E / row.force, 0, 0.018); if (!flat && depth > 0.0015) { const s = D.shape(r, st); if (s.dents.length < 5) { s.prepare(at, 0.03, 0.006, 5000); s.crush(dir, depth, { keep: 0.9, wrinkle: 0.0015, grain: 0.012 }); s.draw(); D.tell(r, b, 'dog-eared'); } }
  if (E > row.open && /newspaper|flyer|comic/.test(nameOf(r)) && (st.out ?? 0) < 4) page(D, r, st, 1 + Math.floor(D.rand() * 2), 0.6);
}
/** B: one page is torn out. */
export function leavesHand(D, r, st) { if ((st.out ?? 0) >= 6) return false; page(D, r, st, 1, 0.3); D.sound('paper_tear', r.p1, 0.3); D.tell(r, null, 'page torn out'); return true; }
function page(D, r, st, n, speed) {
  if (st.out === undefined) { st.out = 0; D.undo(() => { st.out = undefined; }); } st.out += n; const h = [r.bh.x, r.bh.y, r.bh.z].sort((x, y) => x - y); D.sound('page_turn', r.p1, 0.7, 0.9);
  for (let i = 0; i < n; i++) D.after(i * 0.12, () => { if (r.body) D.sheets.emit({ at: r.p1.clone().addScaledVector(UP, h[0] + 0.012), size: [Math.min(0.30, h[1] * 1.92), Math.min(0.42, h[2] * 1.94)], v: new THREE.Vector3((D.rand() - 0.5) * 2 * speed, 0.35 + 0.2 * D.rand(), (D.rand() - 0.5) * 2 * speed) }); });
}
