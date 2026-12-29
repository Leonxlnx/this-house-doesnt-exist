// A whole house at once: 20 rooms with walls, furniture, drawers full of things, doors, switches and dishes. Checks that it stays in place
// and prints what a step costs. Run: node app/test/physics.load.test.mjs
import * as THREE from 'three';
import { H, BOWL, PLATE, TUMBLER, door, drawer, floor, fmt, kit, ok, run, say, test } from './physics.lib.mjs';

const ROOMS = 20, STEP = H;
/** Milliseconds per step: the median and the fastest quarter, because other jobs run on this machine. */
function cost(k, n, each) {
  const t = []; for (let i = 0; i < n; i++) { each?.(i); const a = performance.now(); k.phys.fixed(STEP); t.push(performance.now() - a); if (i % 2) k.phys.update(2 * STEP, 1); }
  t.sort((a, b) => a - b); return { median: t[n >> 1], fast: t[n >> 2], text: `median ${fmt(t[n >> 1], 2)} ms, fastest quarter below ${fmt(t[n >> 2], 2)} ms, worst ${fmt(t.at(-1), 1)} ms` };
}

function room(k, i) {
  const g = k.node('room' + i, [(i % 5) * 9, 0, Math.floor(i / 5) * 9]), prop = (hs) => ({ prop: true, ...hs }); g.updateWorldMatrix(true, false); floor({ ...k, scene: g }, 'wood');
  for (let c = 0; c < 70; c++) k.box(`col_${c}`, [0.4, 0.6, 0.3], [-3.8 + (c % 10) * 0.8, 1.4 + Math.floor(c / 10) * 0.05, -3.7], g);                 // walls, trim, furniture
  k.box('col_table', [2, 0.04, 1], [0, 0.73, 0], g); k.box('col_shelf', [2, 0.03, 0.3], [0, 1.2, 2], g);
  const K = { ...k, scene: g };
  for (let d = 0; d < 6; d++) { const at = [-2.4 + d * 0.7, 0.7, -2]; drawer(K, {}, at, `drawer${i}_${d}`); for (let s = 0; s < 3; s++) k.box(`spoon${d}_${s}`, [0.02, 0.008, 0.16], [at[0] - 0.12 + s * 0.12, 0.7145, at[2] - 0.25], g, prop({ mass: 0.05, mat: 'metal', collider: 'box' })); }
  const leaf = door(K, { name: 'door' + i }); leaf.position.set(3, 0, 0); for (let s = 0; s < 4; s++) k.box('rocker' + s, [0.03, 0.05, 0.01], [-3 + s * 0.2, 1.2, 3], g, { joint: 'rotary', axis: 'x', min: -4, max: 4, feel: 'switch' });
  for (let p = 0; p < 6; p++) k.lathe(`plate${p}`, PLATE, [-0.6, 0.7505 + p * 0.0097, 0], prop({ mass: 0.45, mat: 'ceramic', collider: 'hull' }), g);
  for (let t = 0; t < 4; t++) k.lathe(`glass${t}`, TUMBLER, [-0.1 + t * 0.12, 0.7505, 0.2], prop({ mass: 0.28, mat: 'glass', collider: 'hull', breakable: true }), g);
  k.lathe('bowl', BOWL, [0.6, 0.7505, 0], prop({ mass: 0.6, mat: 'ceramic', collider: 'hull' }), g);
  for (let b = 0; b < 8; b++) k.box(`book${b}`, [0.03, 0.22, 0.16], [-0.5 + b * 0.032, 1.3255, 2], g, prop({ mass: 0.5, mat: 'paper', collider: 'box' }));
  return g;
}

test('a house with 20 rooms rests, and one busy room stays affordable', async () => {
  const k = await kit(), groups = []; let t = performance.now(); for (let i = 0; i < ROOMS; i++) groups.push(room(k, i)); const made = performance.now() - t;
  const each = []; for (let i = 0; i < ROOMS; i++) { t = performance.now(); k.phys.addTree(groups[i], 'room' + i); each.push(performance.now() - t); } t = performance.now(); k.phys.settle(); const settled = performance.now() - t;
  const s = k.phys.stats(); say(`${s.bodies} bodies, ${s.colliders} colliders, ${s.joints} joints, ${s.props} props (meshes ${fmt(made, 0)} ms); a room takes ${fmt([...each].sort((a, b) => a - b)[ROOMS >> 1], 0)} ms to build, the slowest ${fmt(Math.max(...each), 0)}, all together ${fmt(settled, 0)} ms to settle`);
  k.phys.playing = true; const start = new Map([...k.phys.props].map((p) => [p, p.p1.clone()])), rest = cost(k, 240); say(`everything asleep: ${rest.text}`);
  const off = [...start].filter(([p, v]) => p.p1.distanceTo(v) > 0.002).map(([p, v]) => `${p.node.parent?.name}/${p.node.name} ${fmt(p.p1.distanceTo(v) * 1000, 1)} mm`); ok(!off.length, `moved by itself: ${off.slice(0, 5).join(', ')}`);
  ok(k.phys.active.size === 0, `${k.phys.active.size} things still awake`);
  const mine = [...k.phys.props].filter((p) => p.room === 'room7'), pull = k.phys.list.filter((j) => j.room === 'room7' && j.mode !== 'control'); for (const p of mine) p.body.applyImpulse({ x: 0.3 * p.mass, y: 0.8 * p.mass, z: 0.1 * p.mass }, true); for (const j of pull) j.target(j.max * 0.8);
  let most = 0; const busy = cost(k, 240, () => { most = Math.max(most, k.phys.active.size); }); say(`one room in uproar (${most} things awake): ${busy.text}`); const after = cost(k, 480); say(`the 4 seconds after that: ${after.text}, awake ${k.phys.active.size}`);
  const lost = [...k.phys.props].filter((p) => p.p1.y < -0.05); ok(!lost.length, `${lost.length} things fell through the floor`); ok(k.phys.active.size < 6, `${k.phys.active.size} things do not come to rest`); ok(!k.problems.length, k.problems[0]);
  t = performance.now(); for (let i = 0; i < ROOMS; i++) k.phys.removeRoom('room' + i); const e = k.phys.stats(); say(`unloaded in ${fmt(performance.now() - t, 0)} ms, left: ${e.bodies} body, ${e.colliders} collider`); ok(e.props === 0 && e.joints === 0 && e.colliders === 1, 'rooms are gone completely');
});

test('the room loads while somebody walks through the house', async () => {
  const k = await kit(); k.phys.playing = true; const g = room(k, 0), t = performance.now(); k.phys.addTree(g, 'late'); say(`built in ${fmt(performance.now() - t, 0)} ms`); const c = cost(k, 180); say(`first 1.5 seconds: ${c.text}`);
  const below = [...k.phys.props].filter((p) => p.p1.y < p.home.p.y - 0.01); ok(!below.length, `${below.length} things fell while the room appeared`); ok(k.phys.active.size === 0, `${k.phys.active.size} things still awake`); ok(!k.problems.length, k.problems[0]); ok(new THREE.Box3().setFromObject(g).isEmpty() === false, 'room is still there');
});

await run();
