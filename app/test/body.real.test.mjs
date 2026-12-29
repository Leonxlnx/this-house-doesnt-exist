// The body in the rooms as they were built (build/rooms/*.glb): the stairs of the foyer, the sofa and lounge chairs, the dining chairs, the counter stools.
// Run: node app/test/body.real.test.mjs [part of a test name]
import fs from 'node:fs';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { at, cm, fmt, jerk, kit, near, ok, run, say, test } from './body.kit.mjs';

/** Blender coordinates to three.js. */
const B = (x, y, z = 0) => at(x, z, -y), RISE = 0.179;
const loaded = new Map();
async function house(...names) {
  const key = names.join(); if (loaded.has(key)) { const k = loaded.get(key); k.stop(); k.run(0.3); return k; } await MeshoptDecoder.ready; const k = await kit(), box = k.box('col_ground', [40, 0.4, 40], [8, -0.201, -5], k.node('ground', [0, 0, 0], k.scene, { mat: 'wood' })); void box; k.rooms = {};
  for (const n of names) { const buf = fs.readFileSync(new URL(`../../build/rooms/${n}.glb`, import.meta.url)), ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength), g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(ab, ''); g.scene.userData.room = n; k.scene.add(g.scene); k.rooms[n] = g.scene; }
  const t = performance.now(); k.build(); say(`${key}: built in ${fmt((performance.now() - t) / 1000, 1)} s, ${k.phys.seats.length} seats`); k.run(0.6); loaded.set(key, k); return k;
}
const seatsOf = (k, re) => k.phys.seats.filter((s) => { for (let n = s.node; n; n = n.parent) if (re.test(`${n.userData.asset ?? ''} ${n.userData.id ?? ''}`)) return true; return false; });
const name = (s) => { for (let n = s.node; n; n = n.parent) if (n.userData.id && n !== s.node) return n.userData.id; return s.node.name; };
/** Walks up to 1.2 m in front (or beside), sits, looks where the eye is, gets up again. */
function tryOut(k, s, from = null) {
  const { p } = k, w = s.node.getWorldPosition(at(0, 0, 0)), f = at(0, 0, 1).transformDirection(s.node.matrixWorld).setY(0).normalize(), spots = from ? [from] : []; const floor = w.y - 0.6;
  for (const r of [0.75, 0.95, 1.15]) for (const a of [0, 0.6, -0.6, 1.2, -1.2, 1.9, -1.9, 2.6, -2.6]) { const d = f.clone().applyAxisAngle(at(0, 1, 0), a); spots.push(at(w.x + d.x * r, 0, w.z + d.z * r)); } void floor;
  for (const q of spots) { p.teleport(at(q.x, q.y + 0.02, q.z), 0, 0); p.look(w); k.run(0.25); if (Math.hypot(p.position.x - q.x, p.position.z - q.z) > 0.2 || Math.abs(p.position.y - q.y) > 0.06) continue; if (p.seat(s.node)) { const start = p.position.clone(), ys = [], t = k.until(() => p.seats.settled || !p.seats.active, 6, () => ys.push(p.eye.y)); k.run(0.7); if (!p.seated) return { fail: 'thrown off', start }; const eye = p.eye.clone(), over = eye.y - s.node.getWorldPosition(at(0, 0, 0)).y; if (!p.stand()) return { fail: 'cannot get up', start }; const t2 = k.until(() => !p.seats.active, 4, () => ys.push(p.eye.y)); k.run(0.8); return { t, t2, over, eye, start, kink: jerk(ys), end: p.position.clone(), stands: p.eye.y - p.position.y }; } }
  return { fail: 'no way to it' };
}
const report = (n, r) => (r.fail ? `${n}: ${r.fail}` : `${n}: ${fmt(r.t, 1)} s, eye ${fmt(r.over, 2)} over the seat, up ${fmt(r.t2, 1)} s, kink ${cm(r.kink)}`);

test('jump from the third stair of the foyer', async () => {
  const k = await house('f1_foyer'), { p, inp } = k; p.teleport(B(7.6, 5.3, 0.02), 0, 0); p.yaw = 0; k.run(0.3); near(p.position.y, 0, 0.01, 'stands in the foyer'); const land = [];
  k.sys.events.on('land', (e) => land.push([e.speed, e.mat])); const up = Math.PI; p.yaw = up; inp.move.y = 1; k.until(() => p.position.y > 2.5 * RISE, 5); inp.move.y = 0; k.run(0.6); const y0 = p.position.y; say(`stands on stair ${Math.round(y0 / RISE)} at y ${fmt(y0, 2)}, ${B(0, 0) && fmt(-p.position.z, 2)}`); near(y0, 3 * RISE, 0.02, 'third stair');
  p.yaw = 0; inp.move.y = 1; k.press('Space'); const z0 = p.position.z; k.until(() => p.grounded && k.count('land') > 0 && p.position.y < 0.2, 3); inp.move.y = 0; const ys = k.trace(1.6), low = 1.68 - Math.min(...ys); say(`lands ${fmt(Math.abs(p.position.z - z0), 2)} m further with ${fmt(land.at(-1)[0], 1)} m/s on ${land.at(-1)[1]}, knees ${cm(low)}`); near(p.position.y, 0, 0.02, 'on the floor'); ok(land.at(-1)[0] > 3.8 && low > 0.14, 'heavier than a jump on the spot'); near(ys.at(-1), 1.68, 0.02, 'stands');
});

test('living room: every seat, and onto the sofa', async () => {
  const k = await house('f1_living'), { p, inp } = k, list = seatsOf(k, /./); ok(list.length >= 5, 'seats'); let bad = 0; for (const s of list) { const r = tryOut(k, s); say(report(name(s) + ' ' + (s.hs.slot ?? ''), r)); if (r.fail || Math.abs(r.stands - 1.68) > 0.03 || r.end.y > 0.05) { bad++; if (!r.fail) say('   ends at', r.end.toArray().map((x) => fmt(x, 2)).join(' '), 'eye', fmt(r.stands, 2)); } } ok(!bad, `${bad} seats fail`);
  const sofa = seatsOf(k, /sofa/)[1], w = sofa.node.getWorldPosition(at(0, 0, 0)), f = at(0, 0, 1).transformDirection(sofa.node.matrixWorld); p.teleport(at(w.x + f.x * 0.9, 0.02, w.z + f.z * 0.9), 0, 0); k.run(0.3); p.yaw = Math.atan2(f.x, f.z); inp.move.y = 1; k.press('Space'); k.run(0.8); k.stop(); k.run(0.8); say(`after the jump at y ${fmt(p.position.y, 2)}, soft ${!!p.legs.give.row}, sunk ${cm(p.legs.give.x)}`); ok(p.position.y > 0.3 && p.legs.give.row, 'stands on the sofa');
  k.press('Space'); let top = 0; const y0 = p.position.y; k.run(1.4, () => { top = Math.max(top, p.position.y - y0); }); say(`jumping on it: ${cm(top)}`); ok(top > 0.12, 'jumps on the sofa'); const c = [1, 2, 3].map((i) => k.scene.getObjectByName('seat_cushion_' + i)).filter(Boolean); say('seat cushions at', c.map((n) => n.getWorldPosition(at(0, 0, 0)).toArray().map((x) => fmt(x, 2)).join(' ')).join(' | '));
  sofa.node && p.teleport(at(w.x + f.x * 0.9, 0.02, w.z + f.z * 0.9), 0, 0); k.run(0.3); ok(p.seat(sofa.node), 'sits'); k.until(() => p.seats.settled); k.press('KeyC'); ok(p.seats.now?.lie, 'lies down on the sofa'); k.until(() => p.seats.settled); k.run(0.8); say(`lying: eye ${p.eye.toArray().map((x) => fmt(x, 2)).join(' ')}`); ok(p.stand(), 'gets up'); k.until(() => !p.seats.active); k.run(0.8); ok(p.position.y < 0.05, 'on the floor again');
  ok(!k.problems.length, k.problems[0]);
});

test('dining room: every chair at the table', async () => { const k = await house('f1_dining'), list = seatsOf(k, /chair/); ok(list.length >= 6, 'chairs'); let bad = 0; for (const s of list) { const r = tryOut(k, s); say(report(name(s), r)); if (r.fail || Math.abs(r.stands - 1.68) > 0.03) bad++; } ok(!bad, `${bad} chairs fail`); ok(!k.problems.length, k.problems[0]); });

test('kitchen: stools, up on the counter, in the way of the wall cabinets', async () => {
  const k = await house('f1_kitchen'), { p, inp } = k, list = seatsOf(k, /stool/); ok(list.length === 4, 'stools'); let bad = 0; for (const s of list) { const r = tryOut(k, s); say(report(name(s), r)); if (r.fail || Math.abs(r.stands - 1.68) > 0.03) { bad++; } else ok(r.over > 0.6 && r.over < 0.95, 'eye height'); } ok(!bad, `${bad} stools fail`);
  const stool = list[1].node.getWorldPosition(at(0, 0, 0)), side = at(0, 0, 1).transformDirection(list[1].node.matrixWorld); say(`stool at ${stool.toArray().map((x) => fmt(x, 2)).join(' ')}, looks ${side.toArray().map((x) => fmt(x, 1)).join(' ')}`);
  p.teleport(at(stool.x + side.x * 2.6, 0.02, stool.z + side.z * 2.6), 0, 0); k.run(0.3); say(`other side of the island: ${p.position.toArray().map((x) => fmt(x, 2)).join(' ')}`); p.yaw = Math.atan2(side.x, side.z); inp.move.y = 1; k.run(0.9); const at0 = p.position.clone(); k.press('Space'); k.run(1.6); k.stop(); k.run(0.6); say(`from ${at0.toArray().map((x) => fmt(x, 2)).join(' ')} onto the island: ${p.position.toArray().map((x) => fmt(x, 2)).join(' ')}`); ok(p.position.y > 0.85 && p.position.y < 1, 'stands on the island');
  ok(!k.problems.length, k.problems[0]);
});

test('foyer: bench and the edge of a stair', async () => { const k = await house('f1_foyer'), { p } = k, list = seatsOf(k, /bench/); for (const s of list) { const r = tryOut(k, s); say(report(name(s), r)); ok(!r.fail, r.fail); } p.teleport(B(7.6, 5.3, 0.02), 0, 0); k.run(0.3); ok(p.sitAt(B(7.6, 4.4 - 0.267 * 1.4, 2 * RISE)) , 'sits on the second stair'); k.until(() => p.seats.settled); k.run(0.6); say(`on the stairs: ${p.eye.toArray().map((x) => fmt(x, 2)).join(' ')}, looks ${fmt(-Math.sin(p.yaw), 1)} ${fmt(-Math.cos(p.yaw), 1)}`); ok(p.stand(), 'up'); k.until(() => !p.seats.active); ok(!k.problems.length, k.problems[0]); });

await run();
