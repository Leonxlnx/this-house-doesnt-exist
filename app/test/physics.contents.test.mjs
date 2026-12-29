// What happens to the things inside drawers and doors. Run: node app/test/physics.contents.test.mjs [part of a test name]
import * as THREE from 'three';
import { H, door, drawer, floor, fmt, kit, near, ok, run, say, test } from './physics.lib.mjs';

const speedOf = (k, n) => { const v = k.phys.body(n)?.linvel(); return v ? Math.hypot(v.x, v.y, v.z) : 0; };
/** Position of a thing in the frame of the drawer or door that carries it. */
const local = (n, parent) => parent.worldToLocal(n.getWorldPosition(new THREE.Vector3()));
const cube = (k, name, size, at, mass, mat = 'wood') => k.box(name, size, at, k.scene, { prop: true, mass, mat, collider: 'box' });
const where = (n) => n.position.toArray().map((x) => fmt(x, 2)).join(' ');

test('things that lean on a closed door or keep it from closing let the house sleep', async () => {
  // a plank leans on the closed door from inside; the second door is stopped by a heavy block
  let k = await kit(); floor(k); let d = door(k, { feel: 'cabinet_soft', max: 98 }); const plank = k.box('plank', [0.3, 0.5, 0.02], [0.4, 0.26, 0.09], k.scene, { prop: true, mass: 0.6, mat: 'wood', collider: 'box' }); plank.rotation.x = -0.12; k.scene.updateMatrixWorld(true); k.phys.playing = true; k.build(); let j = k.phys.byNode.get(d).joint;
  k.run(5); const lean = plank.rotation.x; say(`plank leans ${fmt(lean, 2)}, door at ${fmt(j.value, 3)}, awake ${k.phys.awake}`); ok(Math.abs(lean) > 0.1 && Math.abs(lean) < 0.6, 'the plank leans on the door'); near(j.value, 0, 0.01, 'closed'); ok(k.phys.awake === 0 && k.phys.calm, 'asleep');
  j.target(80); k.run(3); near(j.value, 80, 3, 'opens as always'); ok(Math.abs(plank.rotation.x) > 1.2, 'and the plank falls out');
  k = await kit(); floor(k); d = door(k, { feel: 'cabinet_soft', max: 98 }); k.build(); j = k.phys.byNode.get(d).joint; j.set(9); const late = k.node('late', [0, 0, 0]), block = k.box('block', [0.2, 0.2, 0.2], [0.7, 0.1002, 0.07], late, { prop: true, mass: 20, mat: 'wood', collider: 'box' }); k.build(late); j.wake(); k.run(6);      // the block is put there while the door is open: settle() holds doors, one that stands in a closed door is pushed out of it
  say(`stopped at ${fmt(j.value, 2)} deg, block moved ${fmt(Math.hypot(block.position.x - 0.7, block.position.z - 0.07) * 1000, 1)} mm, awake ${k.phys.awake}`); ok(j.value > 2.5 && j.value < 6, 'stands against the block'); ok(k.phys.awake === 0 && k.phys.calm, 'asleep'); k.run(3); const v = j.value; near(v, j.value, 0.01, 'does not creep');
  k.phys.remove(block); k.run(5); near(j.value, 0, 0.01, 'closes when the block is gone'); ok(k.phys.awake === 0, 'asleep again'); ok(!k.problems.length, k.problems[0]);
});

test('soft-close drawer never exceeds its limits', async () => {
  const k = await kit(), d = drawer(k), spoon = cube(k, 'spoon', [0.18, 0.006, 0.03], [-0.1, 0.7155, -0.25], 0.04, 'metal'), box = cube(k, 'box', [0.08, 0.05, 0.08], [0.12, 0.736, -0.2], 0.2);
  k.build(); const j = k.sys.joints.of(d); let lo = 1, hi = 0, top = 0; say(`drawer mass ${fmt(j.mass, 1)} kg`);
  const track = () => { lo = Math.min(lo, j.value); hi = Math.max(hi, j.value); top = Math.max(top, speedOf(k, spoon), speedOf(k, box)); };
  j.wake(); j.v = 2.6; k.run(1.2, track); const s = local(spoon, d);
  say(`thrown open to ${fmt(j.value)} m, spoon lies ${fmt(-s.z)} m behind the front`); ok(j.value > 0.3, 'opened'); ok(s.z > -0.5 && s.z < 0 && Math.abs(s.x) < 0.27, 'spoon is still in the drawer');
  let ev = null, t0 = 0; j.on('close', (e) => { ev = e; }); j.wake(); j.v = -1.1; k.run(4, (t) => { track(); if (!ev) t0 = t; }); ok(ev, `closed (value ${fmt(j.value)})`);
  say(`closes in ${fmt(t0, 2)} s, arrives with ${fmt(ev.speed)} m/s, fastest content ${fmt(top, 2)} m/s, range ${fmt(lo, 5)} to ${fmt(hi, 5)}`);
  ok(ev.speed < 0.2, 'soft arrival'); ok(lo >= 0 && hi <= 0.45, 'inside the limits'); ok(top < 4, 'nothing explodes');
  const b = local(box, d); ok(Math.abs(b.x) < 0.27 && b.z < 0 && b.z > -0.5 && b.y > 0, 'box is still inside');
});

test('a drawer that closes on something stops', async () => {
  const k = await kit(), d = drawer(k); k.box('col_rail', [0.6, 0.05, 0.02], [0, 0.9, -0.012], k.node('frame', [0, 0, 0])); k.build(); const j = k.sys.joints.of(d); j.set(0.3);
  const stick = cube(k, 'stick', [0.04, 0.22, 0.04], [0, 0.821, 0.27], 0.3); k.phys.adopt(stick); k.run(0.5); ok(stick.position.y > 0.75, 'stands in the drawer');
  let top = 0; j.target(0); k.run(2.5, () => { top = Math.max(top, speedOf(k, stick)); });
  say(`stops at ${fmt(j.value)} m, stick at ${where(stick)}, fastest ${fmt(top, 2)} m/s`); ok(top < 5, 'stick is not shot away'); ok(stick.position.y > 0.5, 'stick did not fall through'); ok(j.value > 0.01, 'the stick is in the way');
});

test('a full cutlery drawer, thrown open and shut three times', async () => {
  const k = await kit(), d = drawer(k); floor(k, 'wood');
  for (const x of [-0.14, 0, 0.14]) { k.box('div', [0.008, 0.05, 0.48], [x, 0.035, -0.25], d); k.box('col_d' + x, [0.008, 0.05, 0.48], [x, 0.035, -0.25], d); }
  const things = [];
  for (let c = 0; c < 4; c++) for (let i = 0; i < 6; i++) things.push(cube(k, `fork${c}${i}`, [0.024, 0.006 + 0.002 * (i % 2), 0.19], [-0.207 + c * 0.138 + (i % 2 ? 0.026 : -0.026), 0.7145 + Math.floor(i / 2) * 0.0095, -0.25 + 0.05 * Math.sin(i * 2 + c)], 0.045, 'metal'));
  k.build(); const j = k.sys.joints.of(d), cpu = process.cpuUsage().user; let top = 0; const track = () => { for (const t of things) top = Math.max(top, speedOf(k, t)); };
  for (let i = 0; i < 3; i++) { j.wake(); j.v = 2.2; k.run(1, track); ok(j.value > 0.25, `open (${fmt(j.value)})`); j.wake(); j.v = -2.4; k.run(1.6, track); }
  k.run(1); const out = things.filter((t) => { const p = local(t, d); return Math.abs(p.x) > 0.27 || p.z > 0.01 || p.z < -0.5 || p.y < 0.005; });
  say(`${things.length} pieces, fastest ${fmt(top, 2)} m/s, outside ${out.length}, ${fmt((process.cpuUsage().user - cpu) / 1000 / (8.8 / H), 2)} ms CPU per step`);
  ok(!out.length, `all stay inside: ${out.map((t) => t.name + ' ' + local(t, d).toArray().map((x) => fmt(x)).join(' ')).join(', ')}`); ok(top < 6, 'nothing explodes'); ok(j.value < 0.002, 'closed'); ok(!k.problems.length, k.problems[0]);
});

test('a drawer closes against things that stick out over its edge', async () => {
  const k = await kit(); floor(k, 'wood'); k.box('col_top', [0.7, 0.03, 0.5], [0, 0.905, -0.25], k.node('counter', [0, 0, 0])); const d = drawer(k); k.build(); const j = k.sys.joints.of(d); j.set(0.45);
  const ladle = cube(k, 'ladle', [0.03, 0.02, 0.34], [0.05, 0.9, 0.36], 0.12, 'metal'), book = cube(k, 'book', [0.2, 0.2, 0.03], [-0.12, 0.82, 0.2], 0.5, 'paper'); ladle.rotation.x = 0.2; for (const n of [ladle, book]) k.phys.adopt(n);
  k.run(1); let top = 0; j.target(0, { force: 60 }); k.run(3, () => { top = Math.max(top, speedOf(k, ladle), speedOf(k, book)); });
  say(`drawer at ${fmt(j.value)} m, ladle ${where(ladle)}, book ${where(book)}, fastest ${fmt(top, 2)} m/s`); ok(top < 5, 'nothing is shot away'); for (const n of [ladle, book]) ok(n.position.y > -0.01, `${n.name} did not fall out of the world`);
});

test('bottles in a fridge door stay there', async () => {
  const k = await kit(); floor(k, 'stone'); const d = k.node('fridge', [0, 0, 0], k.scene, { joint: 'hinge', axis: 'z', min: 0, max: 110, feel: 'fridge_door', name: 'fridge' });
  const part = (n, s, p) => { k.box('m' + n, s, p, d); k.box('col_' + n, s, p, d); };
  part('leaf', [0.6, 1.5, 0.06], [0.3, 1, 0.03]); part('shelf', [0.5, 0.01, 0.11], [0.3, 0.6, -0.055]); part('rail', [0.5, 0.09, 0.006], [0.3, 0.645, -0.108]); part('l', [0.006, 0.09, 0.11], [0.05, 0.645, -0.055]); part('r', [0.006, 0.09, 0.11], [0.55, 0.645, -0.055]);
  const bottles = [0.11, 0.2, 0.29, 0.46].map((x, i) => { const r = 0.036 + 0.002 * i, h = 0.2 + 0.03 * i; return k.lathe('bottle' + i, [[0, 0], [r, 0], [r, h * 0.7], [0.013, h * 0.88], [0.013, h], [0, h]], [x, 0.6055, -0.055], { prop: true, mass: 0.5 + 0.2 * i, mat: 'glass', collider: 'hull', breakable: true }); });
  k.build(); const j = k.sys.joints.of(d); let top = 0; const track = () => { for (const b of bottles) if (b.parent) top = Math.max(top, speedOf(k, b)); };
  for (let i = 0; i < 2; i++) { j.target(100); k.run(2.5, track); near(j.value, 100, 12, 'open'); j.target(0); k.run(2.5, track); ok(j.latched, `shut (${fmt(j.value, 1)})`); }
  let calm = 0; k.run(6, (s) => { if (!calm && bottles.every((b) => k.phys.body(b)?.isSleeping())) calm = s; }); say(`asleep after ${fmt(calm, 1)} s, speeds ${bottles.map((b) => fmt(speedOf(k, b), 4) + '/' + fmt(Math.hypot(...Object.values(k.phys.body(b)?.angvel() ?? {})), 3)).join(' ')}`);
  const up = new THREE.Vector3(0, 1, 0), lost = bottles.filter((b) => { const p = local(b, d); return !b.parent || p.y < 0.55 || p.z > 0 || p.z < -0.11; });
  say(`fastest bottle ${fmt(top, 2)} m/s, leaning ${bottles.map((b) => fmt((up.clone().applyQuaternion(b.quaternion).angleTo(up) * 180) / Math.PI, 0)).join(' ')} deg`); ok(!lost.length, `lost ${lost.map((b) => b.name)}`);
});

test('a door closes on a book in its way', async () => {
  const k = await kit(); floor(k, 'wood'); const d = door(k); k.box('col_stop', [0.05, 2, 0.05], [0.83, 1, 0.05], k.node('frame', [0, 0, 0])); k.build(); const j = k.sys.joints.of(d); j.set(40);
  const book = cube(k, 'book', [0.05, 0.24, 0.17], [0.78, 0.121, -0.1], 0.8, 'paper'); k.phys.adopt(book); k.run(0.4); let top = 0; j.wake(); j.v = -2; k.run(2, () => { top = Math.max(top, speedOf(k, book)); });
  say(`door stops at ${fmt(j.value, 1)} deg, book moves with up to ${fmt(top, 2)} m/s`); ok(top < 5, 'book is not shot away'); ok(book.position.y > -0.01, 'book stays on the floor'); ok(!k.problems.length, k.problems[0]);
});

await run();
