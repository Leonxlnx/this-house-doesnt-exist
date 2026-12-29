// What lies in a drawer goes along with it (src/physics/ride.js). Run: node app/test/physics.ride.test.mjs [part of a test name]
import * as THREE from 'three';
import { drawer, floor, fmt, kit, ok, run, say, test } from './physics.lib.mjs';

const cube = (k, name, size, at, mass = 0.1) => k.box(name, size, at, k.scene, { prop: true, mass, mat: 'metal', collider: 'box' });
const local = (n, d) => d.worldToLocal(n.getWorldPosition(new THREE.Vector3()));
/** A drawer with six things, shut and asleep. */
async function full(hs) {
  const k = await kit(); floor(k, 'wood'); const d = drawer(k, hs), l = []; for (let i = 0; i < 6; i++) l.push(cube(k, 'fork' + i, [0.024, 0.006, 0.19], [-0.2 + i * 0.08, 0.7135, -0.25])); k.build(); k.phys.playing = true; k.run(2);
  const from = l.map((n) => local(n, d)), off = () => Math.max(...l.map((n, i) => local(n, d).distanceTo(from[i]))) * 1000; return { k, d, l, j: k.sys.joints.of(d), R: k.phys.rides, off };
}
const enabled = (k, l) => l.filter((n) => k.phys.byNode.get(n)?.body?.isEnabled()).length;

test('they go along without a step of their own and lie as they lay', async () => {
  const { k, j, l, R, off } = await full(); let rode = 0, most = 0, awake = 0; const see = () => { if (R.size) { rode++; awake = Math.max(awake, k.phys.awake); } most = Math.max(most, off()); };
  for (let i = 0; i < 2; i++) { j.target(0.4); k.run(2.5, see); ok(j.value > 0.38, `open (${fmt(j.value)})`); ok(!R.size && enabled(k, l) === 6, 'put down'); ok(!k.phys.awake, `asleep when it is open (${k.phys.awake})`); j.target(0); k.run(3, see); ok(j.value < 0.002, `shut (${fmt(j.value)})`); ok(!k.phys.awake, `asleep when it is shut (${k.phys.awake})`); }
  say(`${rode} steps carried, bodies awake meanwhile at most ${awake}, farthest from their place ${fmt(most, 2)} mm, released ${R.spilled}`); ok(R.taken === 4 && !R.spilled, `carried four times (${R.taken}, ${R.spilled})`); ok(most < 1, 'they keep their place'); ok(awake <= 1, 'only the drawer'); ok(!k.problems.length, k.problems[0]);
});

test('a drawer that is thrown lets them go', async () => {
  const { k, d, j, l, R } = await full(); j.wake(); j.v = 2.2; k.run(1.5); ok(R.spilled === 1 && enabled(k, l) === 6, `released (${R.spilled})`); j.wake(); j.v = -2.4; k.run(2.5);
  const out = l.filter((n) => { const p = local(n, d); return Math.abs(p.x) > 0.27 || p.z > 0.01 || p.z < -0.5 || p.y < 0; }); ok(!out.length, `all are still inside (${out.length} are not)`); ok(!k.problems.length, k.problems[0]);
});

test('somebody takes, pushes or removes one while it moves', async () => {
  const { k, j, l, R } = await full(); j.target(0.4); k.run(0.3); ok(R.size === 1, 'carried'); k.phys.impulse(l[2], { x: 0, y: 0.1, z: 0 }); ok(!R.size && enabled(k, l) === 6, 'a push: they are bodies again'); k.run(3); j.target(0); k.run(4); j.target(0.4); k.run(0.3);
  const n = R.size; k.phys.remove(l[4]); k.run(3); ok(!k.phys.byNode.get(l[4]), 'gone'); ok(!R.size && enabled(k, l) === 5, `the others are there (carried ${n})`); ok(!k.problems.length, k.problems[0]);
});

test('something new in an open drawer is simulated until the drawer was shut', async () => {
  const { k, d, j, R } = await full(); j.target(0.4); k.run(2.5); const x = cube(k, 'late', [0.05, 0.05, 0.05], [0, 0.85, 0.12]); k.phys.adopt(x); k.run(2); ok(local(x, d).y < 0.06 && local(x, d).y > 0, 'fell into the drawer'); const n = R.taken;
  j.target(0); k.run(3); ok(R.taken === n, 'not carried with it'); ok(j.value < 0.002, 'shut'); j.target(0.4); k.run(3); ok(R.taken === n + 1, `carried now (${R.taken - n})`); ok(local(x, d).y < 0.06 && local(x, d).z < 0, 'still inside'); ok(!k.problems.length, k.problems[0]);
});

test('something falls into it while it moves', async () => {
  const { k, d, j, R } = await full(); j.target(0.4); k.run(0.4); const x = cube(k, 'visitor', [0.05, 0.05, 0.05], [0, 0.95, 0.05]); k.phys.adopt(x); k.run(3); const p = local(x, d); say(`released ${R.spilled}, visitor at ${fmt(p.y)} over the bottom`); ok(p.y > 0 && p.y < 0.08, 'lies in the drawer, not through it'); ok(!k.problems.length, k.problems[0]);
});

test('a hand stops it and holds it half open', async () => {
  const { k, j, l, R, off } = await full(); j.target(0.4); k.run(0.45); j.stop?.(); j.target(j.value); k.run(2); ok(!R.size && enabled(k, l) === 6 && !k.phys.awake, `put down (${k.phys.awake} awake)`); ok(off() < 1, `${fmt(off(), 2)} mm`); j.target(0); k.run(3); ok(j.value < 0.002 && off() < 1, 'shut'); ok(!k.problems.length, k.problems[0]);
});

await run();
