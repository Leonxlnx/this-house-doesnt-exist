// Mean tests of behaviors/tumble.js, by somebody who did not write it: two things at once, a room that goes away in the middle, odd time steps,
// things inside things, everything taken down in the middle. node app/test/tumble.nasty.test.mjs [part of a name]
import { H, PLATE, THREE, TUMBLER, floor, fmt as f, kit, near, ok, real, run, say, test } from './tumble.lib.mjs';
import { createFx } from '../src/fx/index.js';
import { GROUPS } from '../src/physics/groups.js';

const MUG = [[0, 0], [0.036, 0], [0.041, 0.004], [0.042, 0.09], [0.0405, 0.0935], [0.0385, 0.09], [0.0375, 0.008], [0, 0.007]];
const lights = (k) => { const m = new Map(); k.sys.lights = { group(id) { let g = m.get(id); if (!g) m.set(id, (g = { level: 1, get on() { return this.level > 0; }, set(l) { this.level = l; k.sys.events.emit('light', { id, level: l }); }, toggle() { this.set(this.on ? 0 : 1); } })); return g; } }; };
const outlet = (k, at, parent) => { const o = k.node('wall_outlet', at, parent); o.userData = { asset: 'outlet' }; return o; };
const asleep = (k, l) => l.every((n) => !k.rec(n)?.body || k.rec(n).body.isSleeping()), finite = (r) => [r.p1.x, r.p1.y, r.p1.z, r.q1.x, r.q1.w].every(Number.isFinite);
const clean = (k) => ok(!k.problems.length, `errors: ${k.problems.slice(0, 3).join(' | ')}`);
/** A room of its own next to the floor of the scene, so it can be unloaded. */
const roomOf = (k, id) => { const g = new THREE.Group(); g.name = id; k.scene.add(g); return g; }, load = (k, g, id) => { k.scene.updateMatrixWorld(true); k.phys.addTree(g, id); k.phys.settle(); }, unload = (k, g, id) => { k.phys.removeRoom(id); g.removeFromParent(); };
const table = (k, parent) => k.box('col_t', [1, 0.04, 2.4], [0, 0.72, 0], k.node('table', [0, 0, 0], parent ?? k.scene, { mat: 'wood' }));
const runner = (k, parent) => k.box('runner', [0.35, 0.002, 1.6], [0, 0.7412, 0.45], parent ?? k.scene, { prop: true, mass: 0.3, mat: 'fabric', collider: 'box', strip: 14, name: 'table runner' });

// ---------------------------------------------------------------- two things at once
test('two mugs meet in the air: neither leaves faster than they came, both end at rest', async () => {
  const k = await kit(); floor(k); const hs = { prop: true, mass: 0.34, mat: 'ceramic', strength: 99, collider: 'compound', name: 'mug' }, a = k.lathe('a', MUG, [-1.2, 1.3, 0], hs), b = k.lathe('b', MUG, [1.2, 1.32, 0.01], hs); k.start(); k.run(0.02); k.push(a, [9, 0.6, 0]); k.push(b, [-9, 0.6, 0]); let top = 0, late = 0;
  k.run(6, (t) => { for (const n of [a, b]) { const s = k.rec(n).body.linvel(), v = Math.hypot(s.x, s.y, s.z); if (t > 0.1) top = Math.max(top, v); if (t > 1.5) late = Math.max(late, v); } }); say('fastest after the start', f(top, 1), 'm/s, after 1.5 s', f(late, 1)); ok(top < 12, 'faster than they came'); ok(asleep(k, [a, b]), 'not at rest'); clean(k);
});

test('a picture is hit by two balls in the same moment, and somebody takes it at the same time', async () => {
  for (const grab of [false, true]) {
    const k = await kit(); floor(k); k.box('col_w', [4, 2.6, 0.1], [0, 1.3, -0.05], k.node('wall', [0, 0, 0], k.scene, { mat: 'wood' })); const n = k.box('pic', [0.5, 0.4, 0.025], [0, 1.5, 0.0135], k.scene, { prop: true, mass: 1.4, mat: 'wood', collider: 'box', hang: [0, 0.01, 0.15], name: 'picture' }); const balls = [-0.15, 0.15].map((x, i) => k.ball('b' + i, 0.036, [x, 1.52, 0.7], { prop: true, mass: 0.6, mat: 'food_hard', collider: 'sphere', name: 'ball' })); k.start(); k.run(0.02); const H = [...k.T.hung.values()][0]; for (const b of balls) k.push(b, [0, 0.4, -9]); let taken = false;
    k.run(12, (t) => { if (grab && !taken && t > 0.07) { taken = true; k.sys.events.emit('grab', { node: n }); k.sys.events.emit('drop', { node: n, thrown: true }); } }); ok(!H.joint, 'still hangs'); ok(k.pos(n).y < 0.5, `hangs in the air at ${f(k.pos(n).y, 2)}`); ok(asleep(k, [n, ...balls]), 'not at rest'); clean(k);
  }
});

test('two lamps, one outlet; both fall over at once', async () => {
  const k = await kit(); lights(k); floor(k); outlet(k, [0.4, 0.4, -0.9]); const a = await real(k, 'f1_living', 'floor_lamp', [0, 0.001, 0]), b = await real(k, 'f1_living', 'floor_lamp', [0.7, 0.001, 0.2]); k.go(); k.run(2); const L = [...k.T.lamps.values()], C = L.map((l) => l.cord); say('cords', C.filter(Boolean).length); ok(C.filter(Boolean).length === 1, 'two plugs in one place'); k.push(a, [-0.9, 0, 0.3], [0, 1.4, 0]); k.push(b, [0.9, 0, 0.3], [0.7, 1.4, 0.2]); k.run(12); ok(k.lean(a) > 60 && k.lean(b) > 60, 'they did not fall'); say('they lie at', f(k.lean(a), 0), f(k.lean(b), 0)); ok(asleep(k, [a, b]), 'not at rest'); ok(C.every((c) => !c || (!c.live && c.p.every((p) => Number.isFinite(p.x) && p.y > -0.01 && p.y < 1.8))), 'the cord'); clean(k);
});

test('the runner is pulled away while a vase and a full tray fall on it', async () => {
  const k = await kit(); floor(k); table(k); runner(k); k.go(); const S = [...k.T.strips.values()][0], end = S.links.at(-1), list = []; let i = 0; const drop = (n) => { k.phys.adopt(n); list.push(n); }; let top = 0;
  k.run(3, (t) => { const at = [0.05, 0.4, 0.9]; if (i < 3 && t > at[i]) { drop(k.lathe('m' + i, MUG, [0.02 * i, 0.95, 0.1 + 0.25 * i], { prop: true, mass: 0.34, mat: 'ceramic', strength: 99, name: 'mug' })); i++; } const w = end.body?.linvel(); if (w && t < 2) k.phys.weigh(end.body, { x: 0, y: 0, z: Math.max(-48, Math.min(48, end.mass * (6 / H) * (1.2 - w.z))) }, end.body.worldCom()); for (const l of S.links) top = Math.max(top, l.speed ?? 0); }); k.run(6); say('fastest link', f(top, 1), 'mugs at', list.map((n) => f(k.pos(n).y, 2)).join(' ')); ok(top < 9, 'the cloth explodes'); ok(S.links.every((l) => finite(l) && l.p1.y > -0.02), 'the cloth is under the floor'); ok(asleep(k, [...list, ...S.links.map((l) => l.node)]), 'not at rest');
  // whoever has left the cloth has its own friction again
  for (const n of list) for (const c of k.rec(n).colliders) if (!S.on.has(k.rec(n))) ok(c.friction() > 0.2, `${n.name} is as slippery as ice for ever`); clean(k);
});

// ---------------------------------------------------------------- a room goes in the middle
test('a room goes while its runner is being pulled and somebody else\'s vase stands on it: nothing invisible stays, the vase has its friction back', async () => {
  const k = await kit(); floor(k); table(k); k.build(); const g = roomOf(k, 'r1'); runner(k, g); load(k, g, 'r1'); k.run(0.5); const c = k.lathe('vase', MUG, [0, 0.7425, 0.1], { prop: true, mass: 0.9, mat: 'ceramic', strength: 99, name: 'vase' }); k.phys.adopt(c); k.run(1); const S = [...k.T.strips.values()][0], end = S.links.at(-1), nodes = k.scene.children.length; ok(S.on.size === 1, 'the vase does not count as standing on it');
  // half of it hangs over into a neighbour room when it goes
  k.sys.world = { roomAt: (p) => (p.z > 1.2 ? 'r2' : 'r1') }; k.run(0.9, () => { const w = end.body.linvel(); k.phys.weigh(end.body, { x: 0, y: 0, z: Math.max(-36, Math.min(36, end.mass * (6 / H) * (1.5 - w.z))) }, end.body.worldCom()); }); ok(S.links.some((l) => l.p1.z > 1.2) && S.links.some((l) => l.p1.z < 1.1), 'the test does not pull it far enough'); unload(k, g, 'r1'); delete k.sys.world; k.run(2.5);
  const left = [...k.phys.props].filter((r) => r.strip); say('links left', left.length, 'nodes', nodes, '->', k.scene.children.length); ok(!left.length, `${left.length} invisible plates stay in the house`); ok(k.scene.children.length <= nodes - 14, 'the empty nodes of the links stay in the scene'); const r = k.rec(c); if (r) for (const x of r.colliders) ok(x.friction() > 0.2, `the vase has friction ${f(x.friction(), 2)} for ever`); ok(k.T.strips.size === 0, 'still in the list'); clean(k);
});

test('a room goes while its lamp falls, its picture swings and its cushion is sat on by a pan: no bodies, no cords, no errors stay', async () => {
  const k = await kit(); lights(k); floor(k); k.build(); k.run(0.2); const bodies = k.phys.world.bodies.len(), joints = k.phys.world.impulseJoints.len(), g = roomOf(k, 'r1');
  outlet(k, [0.4, 0.4, -0.9], g); const lamp = await real(k, 'f1_living', 'floor_lamp', [0, 0.001, 0]); g.attach(lamp); const s = await real(k, 'f1_living', 'seat_cushion_2', [1.5, 0.1, 0]); g.attach(s); const pic = k.box('pic', [0.5, 0.4, 0.025], [-1.5, 1.5, 0.0135], g, { prop: true, mass: 1.4, mat: 'wood', collider: 'box', hang: [0, 0.01, 0.15], name: 'picture' }); load(k, g, 'r1'); k.run(0.5); const pan = k.box('pan', [0.24, 0.05, 0.24], [1.5, 0.45, 0], k.scene, { prop: true, mass: 3, mat: 'metal', collider: 'box', name: 'pan' }); k.phys.adopt(pan); k.run(0.6);
  k.push(lamp, [0.9, 0, 0], [0, 1.4, 0]); k.push(pic, [0.35, 0, 0], [-1.5, 1.32, 0.02]); k.run(0.35); ok(k.T.cords.size === 1 && [...k.T.cords][0].live, 'no cord in motion'); unload(k, g, 'r1'); k.run(3); const T = k.T; say(`bodies ${bodies} -> ${k.phys.world.bodies.len()}, joints ${joints} -> ${k.phys.world.impulseJoints.len()}, lamps ${T.lamps.size}, cords ${T.cords.size}, hung ${T.hung.size}, soft ${T.softs.size}`);
  ok(k.phys.world.bodies.len() === bodies + 1, 'bodies stay behind (only the pan may)'); ok(k.phys.world.impulseJoints.len() === joints, 'joints stay behind'); ok(!T.lamps.size && !T.cords.size && !T.hung.size && !T.softs.size, 'lists'); let drawn = 0; k.scene.traverse((n) => { if (/^tumble_(cord|plug)/.test(n.name)) drawn++; }); ok(!drawn, 'the cord hangs in the air'); near(k.pos(pan).y, 0.025, 0.01, 'the pan did not fall to the floor'); clean(k);
});

test('a room goes before its things were met, and comes back at once', async () => {
  const k = await kit(); lights(k); floor(k); k.build(); k.run(0.2); for (let i = 0; i < 3; i++) { const g = roomOf(k, 'r1'); outlet(k, [0.4, 0.4, -0.9], g); const l = await real(k, 'f1_living', 'floor_lamp', [0, 0.001, 0]); g.attach(l); for (let j = 0; j < 20; j++) k.box('x' + j, [0.05, 0.05, 0.05], [-1 + j * 0.07, 0.026, 1], g, { prop: true, mass: 0.1, mat: 'wood', collider: 'box', name: 'x' }); load(k, g, 'r1'); if (i < 2) { k.run(i ? 1 / 120 : 0); unload(k, g, 'r1'); } else k.run(2); } const T = k.T; say(`lamps ${T.lamps.size}, cords ${T.cords.size}, fresh ${T.fresh.length}`); ok(T.lamps.size === 1 && T.cords.size === 1, 'lamps or cords of the first two rooms stay'); clean(k);
});

test('the picture in the hand outlives its room and is not hung on a nail that is gone', async () => {
  const k = await kit(); floor(k); k.build(); const g = roomOf(k, 'r1'), n = k.box('pic', [0.5, 0.4, 0.025], [0, 1.5, 0.0135], g, { prop: true, mass: 1.4, mat: 'wood', collider: 'box', hang: [0, 0.01, 0.15], name: 'picture' }); load(k, g, 'r1'); k.run(0.3); const r = k.rec(n), H = k.T.hung.get(r); ok(H?.joint, 'does not hang'); r.held = true; k.sys.events.emit('grab', { node: n }); r.body.setGravityScale(0, true); k.phys.place(n, new THREE.Vector3(0.05, 1.45, 0.15), r.q1.clone()); k.run(0.1); r.room = null; k.phys.toScene(r); unload(k, g, 'r1'); k.run(0.2); r.held = false; r.body.setGravityScale(1, true); for (const c of r.colliders) c.setCollisionGroups(GROUPS.prop); k.sys.events.emit('drop', { node: n, thrown: false }); k.run(3); say('it is at height', f(k.pos(n).y, 2)); ok(k.pos(n).y < 0.5, 'it hangs in the empty air where its wall was'); ok(asleep(k, [n]), 'not at rest'); clean(k);
});

test('a glass of water goes with its room, or breaks, while it pours', async () => {
  for (const how of ['room', 'break']) { const k = await kit(); k.fx = createFx(k.sys); floor(k); table(k); k.build(); const g = roomOf(k, 'r1'), n = k.lathe('glass', TUMBLER, [0.3, 0.7405, 0], { prop: true, mass: 0.28, mat: 'glass', strength: 99, name: 'glass', container: { inner: [0.031, 0.0348, 0.111], base: 0.009, capacity: 0.35, level: 0.8, content: 'water' } }, g); let i = 0; k.hooks.push((h) => { if (i++ % 2) k.fx.update(2 * h); }); load(k, g, 'r1'); k.run(0.5); ok(k.T.liquids.size === 1, 'no water'); k.push(n, [1.1, 0, 0], [0.3, 0.84, 0]); k.run(0.3); if (how === 'room') { k.fx.roomUnloaded({ group: g }); unload(k, g, 'r1'); } else k.phys.breakNode(n); k.run(2.5); say(how, 'liquids', k.T.liquids.size, 'effects', k.fx.live.size); ok(k.T.liquids.size === 0, 'the water stays in the list'); clean(k); }
});

// ---------------------------------------------------------------- time
test('very small and very large steps: a stack, a cushion with a pan, a lamp with its cord, a picture and a runner stay where they are', async () => {
  for (const [name, h, dt] of [['1/1000 s', 1 / 1000, 1 / 1000], ['1/120 s, ten pictures a second', 1 / 120, 0.1], ['1/30 s', 1 / 30, 1 / 30]]) {
    const k = await kit(); lights(k); floor(k); table(k); runner(k); outlet(k, [1.9, 0.4, -0.9]); const plates = []; for (let i = 0; i < 5; i++) plates.push(k.lathe('p' + i, PLATE, [-1.5, 0.0002 + i * 0.0098, 0], { prop: true, mass: 0.55, mat: 'ceramic', collider: 'compound', name: 'plate' })); const lamp = await real(k, 'f1_living', 'floor_lamp', [1.5, 0.001, 0]), s = await real(k, 'f1_living', 'seat_cushion_2', [0, 0.1, 2.6]); const pic = k.box('pic', [0.5, 0.4, 0.025], [-2.5, 1.5, 0.0135], k.scene, { prop: true, mass: 1.4, mat: 'wood', collider: 'box', hang: [0, 0.01, 0.15], name: 'picture' }); k.go();
    const pan = k.box('pan', [0.24, 0.05, 0.24], [0, 0.42, 2.6], k.scene, { prop: true, mass: 3, mat: 'metal', collider: 'box', name: 'pan' }); k.phys.adopt(pan); k.run(2.5); const all = [...plates, lamp, s, pic, pan], p0 = all.map((n) => k.pos(n)), n = Math.round(6 / h), each = Math.max(1, Math.round(dt / h)); for (const r of k.phys.props) if (r.body) r.body.wakeUp(); let top = 0;
    for (let i = 0; i < n; i++) { k.T.fixed(h); k.phys.fixed(h); k.sys.time += h; if (i % each === each - 1) { k.phys.update(dt, 1); k.T.update(dt); } for (const r of k.phys.active) if (r.awake) top = Math.max(top, r.lv.length()); } k.T.update(0); k.phys.update(0, 1);
    const d = all.map((x, i) => k.pos(x).distanceTo(p0[i]) * 1000), S = [...k.T.strips.values()][0]; say(name.padEnd(32), 'moved mm', d.map((x) => f(x, 1)).join(' '), 'fastest', f(top, 2), 'asleep', String(asleep(k, all))); ok(Math.max(...d) < 6, `${name}: ${all[d.indexOf(Math.max(...d))].name} moved ${f(Math.max(...d), 1)} mm`); ok(S.links.every(finite) && top < 1.2, `${name}: something jumped`); clean(k);
  }
});

test('a thrown ball and a sheet of paper behave the same at 60 and at 10 pictures a second', async () => {
  const go = async (each) => { const k = await kit(); floor(k); const b = k.ball('b', 0.033, [-2, 1.2, 0], { prop: true, mass: 0.06, mat: 'rubber', collider: 'sphere', name: 'ball' }); k.start(); k.hooks.length = 0; for (let i = 0; i < 480; i++) { if (i === 2) k.push(b, [1.6, 1, 0]); k.T.fixed(1 / 120); k.phys.fixed(1 / 120); k.sys.time += 1 / 120; if (i % each === each - 1) { k.phys.update(each / 120, 1); k.T.update(each / 120); } } return k.pos(b); };
  const a = await go(2), b = await go(12); say('ball lies at', f(a.x, 2), 'and', f(b.x, 2)); ok(a.x > -1, 'it was not thrown at all'); near(a.x, b.x, 0.08, 'the ball');
});

// ---------------------------------------------------------------- inside each other
test('things that start inside each other come apart gently: books, mugs, a ball in a cushion, a lamp in the floor', async () => {
  const cases = { 'two books at the same place': (k) => [0, 1].map((i) => k.box('b' + i, [0.16, 0.03, 0.23], [0.002 * i, 0.016 + 0.002 * i, 0], k.scene, { prop: true, mass: 0.7, mat: 'paper', collider: 'box', name: 'book' })), 'two mugs at the same place': (k) => [0, 1].map((i) => k.lathe('m' + i, MUG, [0.004 * i, 0.0005, 0], { prop: true, mass: 0.34, mat: 'ceramic', strength: 99, name: 'mug' })), 'a book half in the floor': (k) => [k.box('b', [0.16, 0.03, 0.23], [0, 0.001, 0], k.scene, { prop: true, mass: 0.7, mat: 'paper', collider: 'box', name: 'book' })], 'an apple in a bowl of plates': (k) => [...[0, 1, 2].map((i) => k.lathe('p' + i, PLATE, [0, 0.0002 + i * 0.006, 0], { prop: true, mass: 0.55, mat: 'ceramic', strength: 99, collider: 'compound', name: 'plate' })), k.ball('a', 0.038, [0, 0.03, 0], { prop: true, mass: 0.18, mat: 'food_hard', collider: 'sphere', name: 'apple' })] };
  for (const [name, make] of Object.entries(cases)) for (const loud of [false, true]) { const k = await kit(); floor(k); const l = make(k); if (loud) k.start(); else k.go(); let top = 0; k.run(5, () => { for (const n of l) { const r = k.rec(n); if (r?.body) { const v = r.body.linvel(); top = Math.max(top, Math.hypot(v.x, v.y, v.z)); } } }); const far = Math.max(...l.map((n) => (k.rec(n) ? Math.hypot(k.pos(n).x, k.pos(n).z) : 9))); say(name, loud ? '(in play)' : '(behind the loading screen)', 'fastest', f(top, 2), 'm/s, farthest', f(far, 2), 'm'); ok(top < 2.2, `${name}: shot out at ${f(top, 1)} m/s`); ok(far < 0.6, `${name}: ${f(far, 2)} m away`); ok(l.every((n) => k.rec(n) && k.pos(n).y > -0.03), `${name}: fell through the floor`); ok(asleep(k, l), `${name}: no rest`); clean(k); }
});

test('things that start inside a cushion: a book and a ball come up, nothing is shot away', async () => {
  for (const sunk of [0.01, 0.03, 0.06]) { const k = await kit(); floor(k); const s = await real(k, 'f1_living', 'seat_cushion_2', [0, 0.1, 0]); k.go(); const S = [...k.T.softs.values()][0], y = S.heightAt(0, 0) + k.rec(s).p1.y, b = k.box('b', [0.16, 0.03, 0.23], [0.1, y + 0.015 - sunk, 0], k.scene, { prop: true, mass: 0.7, mat: 'paper', collider: 'box', name: 'book' }), a = k.ball('a', 0.033, [-0.12, y + 0.033 - sunk, 0], { prop: true, mass: 0.06, mat: 'rubber', collider: 'sphere', name: 'ball' }); k.phys.adopt(b); k.phys.adopt(a); let top = 0; k.run(6, () => { for (const n of [a, b]) top = Math.max(top, k.rec(n).body.linvel().y); }); say(`${sunk * 100} cm deep: fastest upwards`, f(top, 2), 'book', f((k.pos(b).y - 0.015 - y) * 1000, 1), 'ball', f((k.pos(a).y - 0.033 - y) * 1000, 1), 'mm above the cloth'); ok(top < 1.6, 'shot up'); ok(asleep(k, [a, b, s]), 'no rest'); clean(k); }
});

// ---------------------------------------------------------------- cushions
test('a cushion is taken from under a book and a vase, thrown, and other things land on it', async () => {
  const k = await kit(); floor(k); const s = await real(k, 'f1_living', 'seat_cushion_2', [0, 0.1, 0]); k.go(); const S = [...k.T.softs.values()][0], r = k.rec(s), y = S.heightAt(0, 0) + r.p1.y, b = k.box('b', [0.16, 0.03, 0.23], [0, y + 0.02, 0], k.scene, { prop: true, mass: 0.7, mat: 'paper', collider: 'box', name: 'book' }); k.phys.adopt(b); k.run(3); ok(asleep(k, [b]), 'does not lie'); const m0 = r.body.mass(); let top = 0;
  k.push(s, [1.4, 2.6, 0]); k.run(5, () => { top = Math.max(top, k.rec(b).body.linvel().y); }); say('cushion', f(m0, 2), 'kg flew to', f(k.pos(s).x, 2), 'book lies at', f(k.pos(b).y, 3), 'fastest upwards', f(top, 1)); ok(top < 3.6, 'the book is shot up'); ok(k.pos(b).y > -0.01 && asleep(k, [b, s]), 'no rest'); near(m0, r.hs.mass ?? r.mass, 0.05, 'the second shape of the cushion changed its weight');
  const c = k.box('c', [0.2, 0.1, 0.2], [k.pos(s).x, 1.0, k.pos(s).z], k.scene, { prop: true, mass: 2, mat: 'wood', collider: 'box', name: 'box' }); k.phys.adopt(c); k.run(5); ok(asleep(k, [c, s]), 'no rest with a box on it'); ok(k.pos(c).y > 0.05, 'fell through'); clean(k);
});

test('a cushion made of three pieces is as soft as one of one piece', async () => {
  const k = await kit(); floor(k); const s = k.node('seat', [0, 0.0005, 0], k.scene, { prop: true, mass: 3.4, mat: 'fabric', collider: 'compound', soft: 0.03, name: 'seat cushion' }); for (const [i, x] of [-0.22, 0, 0.22].entries()) { k.box('part' + i, [0.219, 0.16, 0.6], [x, 0.08, 0], s); k.box('col_' + i, [0.219, 0.16, 0.6], [x, 0.08, 0], s); } k.go(); const r = k.rec(s), S = [...k.T.softs.values()][0]; ok(S, 'not soft'); const top = S.heightAt(0, 0) + r.p1.y, n = k.box('pan', [0.24, 0.1, 0.24], [0.02, top + 0.06, 0], k.scene, { prop: true, mass: 6, mat: 'metal', collider: 'box', name: 'pan' }); k.phys.adopt(n); k.run(5); const d = (top - (k.pos(n).y - 0.05)) * 1000; say('colliders', r.colliders.length, 'sunk', f(d, 1), 'mm'); ok(d > 4 && d < 35, 'it does not give way'); ok(asleep(k, [n, s]), 'no rest'); near(r.body.mass(), 3.4, 0.05, 'weight'); clean(k);
});

// ---------------------------------------------------------------- everything taken down in the middle
test('everything is taken down in the middle: no errors, and physics goes on alone', async () => {
  const k = await kit(); lights(k); floor(k); table(k); runner(k); outlet(k, [1.9, 0.4, -0.9]); const lamp = await real(k, 'f1_living', 'floor_lamp', [1.5, 0.001, 0]), pic = k.box('pic', [0.5, 0.4, 0.025], [-2.5, 1.5, 0.0135], k.scene, { prop: true, mass: 1.4, mat: 'wood', collider: 'box', hang: [0, 0.01, 0.15], name: 'picture' }); k.go(); k.push(lamp, [0.9, 0, 0], [1.5, 1.4, 0]); k.push(pic, [0.4, 0, 0], [-2.5, 1.32, 0.02]); k.run(0.4); k.T.dispose(); k.hooks.length = 0; k.sys.events.emit('grab', { node: pic }); k.sys.events.emit('drop', { node: pic, thrown: false }); k.run(3); let drawn = 0; k.scene.traverse((n) => { if (/^tumble_/.test(n.name)) drawn++; }); say('left in the scene', drawn); ok(!drawn, 'drawings stay'); ok(finite(k.rec(lamp)), 'the lamp is nowhere'); clean(k);
});
test('one hit, one mark: where the board is torn open nothing is painted, and an older dent there goes', async () => {
  const k = await kit(); floor(k); k.box('col_w', [4, 2.6, 0.1], [0, 1.3, -0.05], k.node('wall', [0, 0, 0], k.scene, { mat: 'wood' })); const w = k.box('w', [4, 2.6, 0.1], [0, 1.3, -0.05]); w.material = new THREE.MeshStandardMaterial(); w.material.name = 'paint_wall_white'; k.go(); const M = k.T.marks, g = w.geometry;
  const shown = () => { const P = M.mesh?.geometry.attributes.position; let c = 0; for (let i = 0; P && i < M.n * 4; i += 4) if (Math.hypot(P.getX(i) - P.getX(i + 2), P.getY(i) - P.getY(i + 2)) > 1e-4) c++; return c; };
  const hit = (name, v) => { const n = k.ball(name, 0.038, [0, 1.4, 0.4], { prop: true, collider: 'sphere', name, mass: 0.34, mat: 'ceramic', strength: 99 }); k.phys.adopt(n); k.run(0.02); k.push(n, [0, 0.4 * 9.81 / v / 2, -v]); k.run(0.5); };
  hit('soft', 5); const before = shown(); ok(before > 0, 'the soft hit left nothing'); hit('hard', 13); ok(w.geometry !== g, 'the board is whole, the test proves nothing'); ok(shown() === 0, `${shown()} painted marks hang over the hole`); say(`${before} mark, then a hole and none`);
});
run();
