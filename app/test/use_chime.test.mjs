// The wind chime at the patio: silent in still air, a note now and then in a breeze, a run in a gust, and it rings when somebody bumps into it. Real physics, no sound card.
//   node app/test/use_chime.test.mjs [part of a name]
import { kit, THREE } from './tumble.lib.mjs';
import { suite } from './interact.kit.mjs';
import chime from '../src/behaviors/use_chime.js';
import table from '../src/behaviors/use_table.js';

const { test, ok, run } = suite();
const HS = { prop: true, mass: 0.74, mat: 'metal', name: 'wind chime', hang: [0, 0, 0] };
async function make(turn = 0) {
  const k = await kit(), n = new THREE.Object3D(); n.name = 'chime'; n.userData = { id: 'chime', hs: JSON.stringify(HS) }; n.position.set(0, 2.2228, 0.24); n.rotation.y = turn; k.scene.add(n);
  const col = (s, y) => { const m = new THREE.Mesh(new THREE.BoxGeometry(...s)); m.name = 'col_' + y; m.position.y = y; n.add(m); }; col([0.1, 0.016, 0.1], -0.157); col([0.09, 0.36, 0.09], -0.364); col([0.05, 0.086, 0.03], -0.682);
  k.notes = []; k.wind = 0; k.sys.audio.tone = (o) => { k.notes.push([o.freq, o.db]); return { stop() {} }; }; let t = 0; k.sys.fx = { windAt: (p, out) => out.set(k.wind * (1 + 0.25 * Math.sin((t += 1 / 120) * 0.7)), 0, 0) };
  k.go(); const c = Object.create(chime); c.node = n; c.setup(n, HS, k.sys); let i = 0; k.hooks.push((h) => { if (i++ % 2 === 0) c.update(2 * h); }); k.c = c; k.n = n; return k;
}
test('it is found by its name', () => { ok(table.of({}, HS).join() === 'use_chime', table.of({}, HS).join()); });
test('still air: not a sound, and it sleeps', async () => { const k = await make(); k.run(2); const was = k.notes.length; k.run(20); ok(k.notes.length === was && was === 0, `${was} ${k.notes.length}`); ok(!k.rec(k.n).awake, 'awake'); });
test('a breeze gives a note now and then, a gust many on all tubes, and it leans a little', async () => {
  const k = await make(Math.PI); k.run(1); k.wind = 1.3; k.run(60); const few = k.c.count; k.wind = 3.7; let lean = 0; const n0 = k.c.count; for (let i = 0; i < 60; i++) { k.run(1); lean = Math.max(lean, k.lean(k.n)); } const many = k.c.count - n0;
  ok(few < 25, `breeze ${few} a minute`); ok(many > 50 && many < 260, `gust ${many} a minute`); const f = new Set(k.notes.filter((x) => x[0] < 1300).map((x) => Math.round(x[0]))); ok(f.size === 5, `tubes ${[...f]}`); ok(lean > 0.2 && lean < 12, `lean ${lean}`); ok(k.notes.every((x) => x[1] <= 70 && x[1] > 5), 'level'); ok(k.rec(k.n).p1.distanceTo(new THREE.Vector3(0, 2.2228, 0.24)) < 0.05, 'still on its hook');
  k.wind = 0; k.run(25); const end = k.c.count; k.run(5); ok(k.c.count === end, 'quiet again');
});
test('a shoulder makes it ring', async () => { const k = await make(); k.run(2); k.push(k.n, [0.7, 0, 0]); k.run(3); ok(k.c.count >= 3, `${k.c.count} strikes`); ok(Math.max(...k.notes.map((x) => x[1])) > 52, 'loud enough'); });
run();
