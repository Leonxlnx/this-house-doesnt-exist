// The public API and the bookkeeping: settling, sleeping, contacts, water, spawning, removing, rooms. Run: node app/test/physics.world.test.mjs [part of a test name]
import * as THREE from 'three';
import { H, PLATE, TUMBLER, drawer, floor, fmt, kit, near, ok, run, say, test } from './physics.lib.mjs';

const at = (x, y, z) => new THREE.Vector3(x, y, z), crate = (k, name, pos, size = 0.1, mass = 0.3, parent = undefined) => k.box(name, [size, size, size], pos, parent, { prop: true, mass, mat: 'wood', collider: 'box' });
const asleep = (k) => [...k.phys.props].filter((p) => p.body.isSleeping()).length;

test('a loaded room is at rest and nothing is redrawn', async () => {
  const k = await kit(); floor(k, 'wood'); const all = []; for (let i = 0; i < 60; i++) { const x = (i % 10) * 0.35 - 1.6, z = Math.floor(i / 10) * 0.35 - 0.9; if (i % 3) all.push(crate(k, 'c' + i, [x, 0.0505, z]), crate(k, 'd' + i, [x + 0.004, 0.151, z])); else all.push(k.lathe('g' + i, TUMBLER, [x, 0.0005, z], { prop: true, mass: 0.28, mat: 'glass', collider: 'hull' })); }
  const falling = crate(k, 'falling', [0, 0.6, 2]), before = all.map((n) => n.position.clone()), settle = k.phys.settle.bind(k.phys); let cpu = 0; k.phys.settle = (room) => { const c = process.cpuUsage().user; settle(room); cpu = (process.cpuUsage().user - c) / 1000; };
  const t = performance.now(); k.build(); say(`${all.length} things built and settled in ${fmt(performance.now() - t, 0)} ms, settling took ${fmt(cpu, 0)} ms CPU`); ok(asleep(k) >= all.length, `asleep ${asleep(k)} of ${all.length}`); k.run(1); ok(all.every((n, i) => n.position.equals(before[i])), 'positions in the scene are untouched'); near(falling.position.y, 0.05, 0.002, 'a thing in the air falls down'); ok(asleep(k) === all.length + 1, 'everything sleeps'); ok(!k.problems.length, k.problems[0]);
  const c = process.cpuUsage().user; k.run(5); say(`${fmt((process.cpuUsage().user - c) / 600000, 3)} ms CPU per step when all sleep`);
});

test('taking away what others lean on wakes them, contacts are reported', async () => {
  const k = await kit(); floor(k, 'stone'); const a = crate(k, 'a', [0, 0.0505, 0]), b = crate(k, 'b', [0, 0.151, 0]), c = crate(k, 'c', [0, 0.2515, 0]); k.build(); k.run(0.2); const hits = []; const off = k.phys.contacts(c, (e) => hits.push(e)); k.phys.remove(a); ok(!a.parent, 'removed from the scene'); k.run(1);
  near(b.position.y, 0.05, 0.003, 'the next one falls down'); near(c.position.y, 0.15, 0.003, 'and the one on top'); ok(hits.length > 0 && hits[0].other === b && hits[0].impulse > 0, 'contact callback'); say(`${hits.length} contacts, first ${fmt(hits[0].impulse, 3)} N s at ${fmt(hits[0].speed, 2)} m/s`); off();
  const d = crate(k, 'd', [1, 0.5, 0], 0.08, 0.2); ok(k.phys.adopt(d), 'adopt'); k.run(0.6); near(d.position.y, 0.04, 0.002, 'an adopted node falls'); k.phys.place(d, at(1, 0.3, 0.5)); k.run(1 / 60); near(d.position.z, 0.5, 0.01, 'placed'); d.userData.asset = 'crate'; k.phys.templates.set('crate', d); const s = k.phys.spawn('crate', at(-1, 0.3, 0)); ok(s, 'spawned'); k.run(0.6); near(s.position.y, 0.04, 0.002, 'a spawned one too');
});

test('wood swims, metal sinks', async () => {
  const k = await kit(); floor(k, 'stone'); const w = k.node('tub', [0, 0, 0]); for (const [x, z, sx, sz] of [[-0.5, 0, 0.04, 1], [0.5, 0, 0.04, 1], [0, -0.5, 1, 0.04], [0, 0.5, 1, 0.04]]) k.box('col_' + x + z, [sx, 0.5, sz], [x, 0.25, z], w);
  const duck = crate(k, 'duck', [0.1, 0.45, 0], 0.08, 0.2), cup = k.box('steel', [0.05, 0.05, 0.05], [-0.1, 0.45, 0], k.scene, { prop: true, mass: 0.9, mat: 'metal', collider: 'box' }); k.build(); const off = k.phys.addWater({ contains: (x, z) => Math.abs(x) < 0.48 && Math.abs(z) < 0.48, level: () => 0.35, bottom: 0 }); k.phys.body(duck).wakeUp(); k.phys.body(cup).wakeUp();
  k.run(5); const draught = 0.35 - (duck.position.y - 0.04); say(`wood floats ${fmt(draught * 1000, 0)} mm deep, theory ${fmt((0.2 / 1000 / 0.0064) * 1000, 0)} mm; steel lies at ${fmt(cup.position.y, 3)}`); near(draught, 0.2 / 1000 / 0.0064, 0.008, 'draught'); near(cup.position.y, 0.025, 0.004, 'steel on the ground'); off();
});

test('controls on a loose thing move with it, a room can be unloaded', async () => {
  const k = await kit(); floor(k, 'wood'); const jar = k.box('jar', [0.1, 0.14, 0.1], [0, 0.0705, 0], k.scene, { prop: true, mass: 0.6, mat: 'glass', collider: 'box' }), lid = k.node('jarlid', [0, 0.07, 0], jar, { joint: 'rotary', axis: 'z', min: 0, max: 180, feel: 'knob' }); k.box('lidmesh', [0.09, 0.02, 0.09], [0, 0.01, 0], lid);
  k.build(); const j = k.sys.joints.of(lid); ok(j && j.mode === 'control', 'lid is a control'); j.target(90); k.run(1.3); near(j.value, 90, 1, 'lid turns'); k.phys.body(jar).setLinvel({ x: 1.5, y: 1, z: 0 }, true); k.run(1); say(`jar thrown to x ${fmt(jar.position.x, 2)}`); ok(jar.position.x > 0.15, 'jar flies'); const p = lid.getWorldPosition(new THREE.Vector3()), hit = k.phys.raycast(at(p.x, 1, p.z), at(0, -1, 0), 2); ok(hit && (hit.node === lid || hit.node === jar), 'the ray still finds it');
  k.phys.removeRoom('test'); const s = k.phys.stats(); say(JSON.stringify(s)); ok(s.props === 0 && s.joints === 0 && s.bodies === 1, 'all gone'); ok(s.colliders === 1, 'only the player is left'); k.run(0.1); ok(!k.problems.length, k.problems[0]);
});

test('a thing that was carried to another room survives when its own room is unloaded', async () => {
  const k = await kit(); floor(k, 'wood'); k.phys.addTree(k.scene, 'house'); const g = k.node('kitchen', [0, 0, 0]), names = ['stays', 'moved', 'taken'], c = names.map((n, i) => crate(k, n, [i * 0.4, 0.0505, 0], 0.1, 0.3, g)); k.phys.addTree(g, 'kitchen'); k.sys.world = { roomAt: (p) => (p.z > 2 ? 'hall' : 'kitchen') };
  k.run(0.1); k.phys.place(c[1], at(0.4, 0.06, 1)); k.phys.place(c[2], at(0.8, 0.06, 3)); k.run(1); ok(c[1].parent === k.scene && c[2].parent === k.scene, 'travelling things hang at the scene'); k.phys.removeRoom('kitchen'); g.removeFromParent(); k.run(0.5);
  ok(!k.phys.byNode.has(c[0]) && !k.phys.byNode.has(c[1]) && !c[1].parent, 'what is in the room goes with it'); ok(k.phys.byNode.get(c[2])?.room === 'hall' && c[2].parent === k.scene, 'the other one now belongs to the hall'); near(c[2].position.y, 0.05, 0.002, 'and still lies there'); ok(!k.problems.length, k.problems[0]);
});

test('a room in pieces while the house goes on: the house first, loose things wait for each other', async () => {
  // the shelf comes last in the file, what stands on it first: nothing may fall
  const k = await kit(), g = k.node('late', [0, 0, 0]), plates = []; k.phys.playing = true; for (let i = 0; i < 5; i++) plates.push(k.lathe('p' + i, PLATE, [0, 0.7505 + i * 0.0097, 0], { prop: true, mass: 0.45, mat: 'ceramic', collider: 'hull' }, g));
  const d = drawer({ ...k, scene: g }, {}, [2, 0.7, 0]), spoon = k.box('spoon', [0.02, 0.008, 0.16], [0, 0.0145, -0.25], d, { prop: true, mass: 0.05, mat: 'metal', collider: 'box' }); floor({ ...k, scene: g }, 'wood'); k.box('col_shelf', [1, 0.03, 0.4], [0, 0.735, 0], g); k.scene.updateMatrixWorld(true);
  const steps = k.phys.roomLoaded({ id: 'late', group: g }), kinds = []; let n = 0, longest = 0; for (;;) { const t = performance.now(), done = steps.next().done; longest = Math.max(longest, performance.now() - t); if (done) break; n++; if (n % 3 === 0) k.run(1 / 60); const kind = [...k.phys.recs.values()].filter((r) => r.room === 'late').at(-1)?.kind; if (kind && kinds.at(-1) !== kind) kinds.push(kind); }
  say(`${n} pieces, longest ${fmt(longest, 1)} ms, order ${kinds.join(' ')}`); ok(n > 30, 'not in pieces'); ok(kinds[0] === 'static' && kinds.lastIndexOf('static') === 0, 'the house comes first'); ok(plates.every((p, i) => Math.abs(k.phys.byNode.get(p).p1.y - 0.7505 - i * 0.0097) < 0.001), 'something moved while the room was built');
  k.run(2.5); near(plates[0].position.y, 0.75, 0.002, 'lowest plate'); near(plates[4].position.y, 0.7893, 0.003, 'highest plate'); ok(k.phys.awake === 0, 'asleep'); ok(k.phys.calm, 'calm'); near(spoon.getWorldPosition(new THREE.Vector3()).y, 0.7145, 0.003, 'spoon in its drawer'); ok(k.phys.byNode.get(d).joint.idle, 'drawer at rest');
  const e = k.node('gone', [6, 0, 0]); floor({ ...k, scene: e }, 'wood'); for (let i = 0; i < 6; i++) k.lathe('g' + i, TUMBLER, [i * 0.1, 0.0005, 0], { prop: true, mass: 0.2, mat: 'glass' }, e); k.scene.updateMatrixWorld(true); const had = k.phys.stats(), h = k.phys.roomLoaded({ id: 'gone', group: e }); while (k.phys.stats().props < had.props + 3) ok(!h.next().done, 'done too early'); k.run(0.1); k.phys.roomUnloaded({ id: 'gone' }); ok(h.next().done, 'goes on after unloading'); k.run(0.1); const now = k.phys.stats(); say(JSON.stringify(now)); ok(now.props === had.props && now.colliders === had.colliders && now.bodies === had.bodies, 'something is left of a room that was unloaded half built'); ok(!k.problems.length, k.problems[0]);
});

test('things of a room that arrives late join in turns, neighbours together', async () => {
  const k = await kit(); k.phys.playing = true; const g = k.node('late', [0, 0, 0]); floor({ ...k, scene: g }, 'wood'); const towers = []; for (let i = 0; i < 20; i++) towers.push([0, 1, 2].map((n) => k.box(`c${i}_${n}`, [0.06, 0.06, 0.06], [(i % 5) * 0.4 - 1, 0.0302 + n * 0.0602, Math.floor(i / 5) * 0.4 - 1], g, { prop: true, mass: 0.1, mat: 'wood', collider: 'box' })));
  k.scene.updateMatrixWorld(true); k.phys.addTree(g, 'late'); const on = (c) => k.phys.byNode.get(c).body.isEnabled(); let most = 0, split = 0; for (let i = 0; i < 1200 && (i < 10 || k.phys.arriving.length || k.phys.awake); i++) { k.run(H); most = Math.max(most, k.phys.awake); for (const t of towers) if (new Set(t.map(on)).size > 1) split++; k.time = i * H; }
  say(`at most ${most} awake at once, all there and asleep after ${fmt(k.time, 1)} s`); ok(most <= 26, 'too many at once'); ok(split === 0, 'a tower was torn apart'); ok(towers.flat().every(on), 'some never came'); ok(k.phys.awake === 0, 'asleep'); for (const t of towers) near(t[2].position.y, 0.1506, 0.002, 'tower stands');
  const e = k.node('gone', [4, 0, 0]); floor({ ...k, scene: e }, 'wood'); for (let i = 0; i < 40; i++) k.box('g' + i, [0.05, 0.05, 0.05], [(i % 8) * 0.3 - 1, 0.0252, Math.floor(i / 8) * 0.3 - 1], e, { prop: true, mass: 0.1, mat: 'wood', collider: 'box' }); k.scene.updateMatrixWorld(true); const had = k.phys.stats(); k.phys.addTree(e, 'gone'); k.run(0.2); ok(k.phys.arriving.length > 0, 'some still wait'); k.phys.roomUnloaded({ id: 'gone' }); k.run(1); const now = k.phys.stats(); ok(now.bodies === had.bodies && now.colliders === had.colliders && !k.phys.arriving.length, 'leftovers'); ok(!k.problems.length, k.problems[0]);
});

test('ten plates knocked over fall apart into a heap that sleeps', async () => {
  const k = await kit(); floor(k, 'wood'); const plates = []; for (let i = 0; i < 6; i++) plates.push(k.lathe('p' + i, PLATE, [0.001 * i, 0.0005 + i * 0.0097, 0], { prop: true, mass: 0.45, mat: 'ceramic', collider: 'hull' })); k.build(); let top = 0; k.phys.impulse(plates[4], { x: 0.9, y: 0, z: 0 }, at(0, 0.055, 0));
  const c = process.cpuUsage().user; k.run(4, () => { for (const p of plates) { const v = k.phys.body(p).linvel(); top = Math.max(top, Math.hypot(v.x, v.y, v.z)); } }); say(`fastest ${fmt(top, 2)} m/s, asleep ${asleep(k)}/6, spread ${fmt(Math.max(...plates.map((p) => p.position.x)), 2)} m, ${fmt((process.cpuUsage().user - c) / 480000, 2)} ms CPU per step`); ok(top < 3, 'nothing explodes'); ok(plates.every((p) => p.position.y > -0.002 && p.position.y < 0.1), 'all above the floor'); ok(asleep(k) >= 5, 'comes to rest');
});

await run();
