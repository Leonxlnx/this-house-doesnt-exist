// Things that lay still are switched off while nobody is near (world/crowd.js) and come back: exactly where they were, asleep, without half a second of steps. Whoever was moved meanwhile falls as ever.
// Run: node app/test/physics.back.test.mjs
import * as THREE from 'three'; import { BOWL, PLATE, floor, fmt, kit, ok, run, say, test } from './physics.lib.mjs';

/** A table with a stack of plates, a bowl on it, cans in two layers and a ball. */
async function table() {
  const k = await kit(); floor(k, 'wood'); k.box('col_top', [1.6, 0.04, 0.8], [0, 0.9, 0], k.node('top', [0, 0, 0], k.scene, { mat: 'wood' })); const out = [], lathe = (name, prof, at) => { const n = k.node(name, at, k.scene, { prop: true, mass: 0.4, mat: 'ceramic', collider: 'hull' }), m = new THREE.Mesh(new THREE.LatheGeometry(prof.map(([x, y]) => new THREE.Vector2(x, y)), 32), new THREE.MeshBasicMaterial()); m.name = name + '_mesh'; n.add(m); out.push(n); };
  for (let i = 0; i < 6; i++) lathe('plate' + i, PLATE, [-0.4, 0.9205 + i * 0.0097, 0]); lathe('bowl', BOWL, [-0.05, 0.9205, 0.1]); for (let i = 0; i < 12; i++) { const n = k.node('box' + i, [0.2 + (i % 3) * 0.09, 0.9205 + Math.floor(i / 6) * 0.1003, -0.2 + (Math.floor(i / 3) % 2) * 0.09], k.scene, { prop: true, mass: 0.2, mat: 'cardboard', collider: 'box' }); k.box('body', [0.08, 0.1, 0.08], [0, 0.05, 0], n); out.push(n); }
  k.scene.updateMatrixWorld(true); k.build(); k.phys.playing = true; k.run(2); const rec = out.map((n) => k.phys.byNode.get(n)); ok(!k.phys.awake, 'the table is not at rest'); return { k, rec, phys: k.phys };
}
const pos = (l) => l.map((r) => ({ ...r.body.translation() })), far = (l, at) => Math.max(...l.map((r, i) => { const t = r.body.translation(), a = at[i]; return Math.hypot(t.x - a.x, t.y - a.y, t.z - a.z); })) * 1000, off = (l) => { for (const r of l) r.body.setEnabled(false); }, on = (l) => { for (const r of l) { r.body.setEnabled(true); r.body.wakeUp(); } };
const steps = (phys) => { const w = phys.world, P = Object.getPrototypeOf(w), plain = P.step; let n = 0; P.step = function (q) { n++; return plain.call(this, q); }; return () => { P.step = plain; return n; }; };

test('what comes back lies where it lay and sleeps at once', async () => {
  const { k, rec, phys } = await table(), at = pos(rec); off(rec); k.run(0.5); on(rec); const count = steps(phys); k.run(1 / 60); const first = phys.awake; k.run(1); const n = count(); say(`${rec.length} things: awake after the first step ${first}, steps of the world in a second ${n}, farthest ${fmt(far(rec, at), 4)} mm`);
  ok(first === 0, `${first} are awake`); ok(n <= 12, `${n} steps`); ok(far(rec, at) < 0.1, `moved ${fmt(far(rec, at))} mm`); ok(!k.problems.length, k.problems[0]);
  for (const r of rec) r.body.wakeUp(); k.run(2); say(`all woken: farthest ${fmt(far(rec, at), 2)} mm`); ok(far(rec, at) < 1.5, `they do not carry each other any more: ${fmt(far(rec, at))} mm`); ok(!phys.awake, 'still awake');
});
test('one of them in the hand: the others carry on as usual', async () => {
  const { k, rec, phys } = await table(), at = pos(rec); off(rec); k.run(0.3); on(rec); k.run(0.3); const top = rec[18]; top.body.setTranslation({ x: 0, y: 1.6, z: 0.9 }, true); k.run(1.5); const t = top.body.translation(); say(`dropped from 1.6 m: lies at ${fmt(t.y, 3)} m`); ok(t.y < 0.05, 'it hangs in the air'); ok(far(rec.filter((r) => r !== top), at.filter((_, i) => rec[i] !== top)) < 1, 'the others moved');
});
test('moved or pushed in the same moment: it falls', async () => {
  for (const [what, fn] of [['moved while off', (r) => { r.body.setTranslation({ x: 0, y: 1.6, z: 0.9 }, false); }], ['moved after', null], ['pushed after', (r, late) => late && r.body.setLinvel({ x: 0, y: 2, z: 1.8 }, true)]]) {
    const { k, rec, phys } = await table(), r = rec[18]; off(rec); k.run(0.3); if (what === 'moved while off') fn(r); on(rec); if (what === 'moved after') r.body.setTranslation({ x: 0, y: 1.6, z: 0.9 }, true); if (what === 'pushed after') fn(r, true); k.run(2); const t = r.body.translation(); say(`${what}: ${fmt(t.y, 3)} m`); ok(t.y < 0.05, `${what}: it hangs at ${fmt(t.y)} m`);
  }
});
test('while a door swings open they sleep too, and the door goes on', async () => {
  const { k, rec, phys } = await table(), d = k.node('door', [-3, 0, -2], k.scene, { joint: 'hinge', axis: 'z', min: 0, max: 100, name: 'cupboard', feel: 'cabinet_soft' }); k.box('leaf', [0.5, 0.7, 0.02], [0.25, 1.4, 0], d); k.box('col_1', [0.5, 0.7, 0.02], [0.25, 1.4, 0], d); k.scene.updateMatrixWorld(true); phys.addTree(d); k.run(1); const j = phys.jointOf(d), at = pos(rec);
  for (const back of [false, true]) { if (back) { off(rec); k.run(0.3); } j.target(90); k.run(0.4); const v0 = j.v, h0 = phys.hushed ?? 0; if (back) on(rec); k.run(1 / 60); const v1 = j.v, others = phys.moving.length; k.run(2); say(`${back ? 'things come back' : 'door alone'}: speed ${fmt(v0)} -> ${fmt(v1)}, others awake ${others}, brought in quietly ${(phys.hushed ?? 0) - h0}, opens to ${fmt(j.value, 1)}, farthest ${fmt(far(rec, at), 3)} mm`); ok(j.value > 80, 'the door stopped'); if (back) { ok(others === 0, `${others} are awake`); ok(Math.abs(v1 - v0) < 0.4, 'the door jerked'); } ok(far(rec, at) < 0.2, 'something moved'); j.target(0); k.run(3); }
});
test('while something else is under way they sleep too, and it goes on', async () => {
  const { k, rec, phys } = await table(), at = pos(rec), n = k.node('ball', [-3, 0.0401, 1.5], k.scene, { prop: true, mass: 0.3, mat: 'wood', collider: 'box' }); k.box('body', [0.08, 0.08, 0.08], [0, 0.04, 0], n); const r = phys.adopt(n); k.run(1); off(rec); k.run(0.3);
  r.body.setTranslation({ x: -3, y: 1.6, z: 1.5 }, true); r.body.setLinvel({ x: 1, y: 0, z: 0 }, true); k.run(0.2); const v0 = { ...r.body.linvel() }, y0 = r.body.translation().y; r.body.setAngvel({ x: 0, y: 1, z: 0 }, false); on(rec); k.run(1 / 60); const v1 = r.body.linvel(), y1 = r.body.translation().y, awake = phys.awake;
  say(`falls with ${fmt(v0.y)} -> ${fmt(v1.y)} m/s, sideways ${fmt(v0.x)} -> ${fmt(v1.x)}, ${fmt((y0 - y1) * 1000, 1)} mm in this step; awake ${awake}`); ok(awake === 1, `${awake} are awake`); ok(Math.abs(v1.y - v0.y + 9.81 / 60) < 0.05 && Math.abs(v1.x - v0.x) < 0.02, 'it lost its speed'); ok(Math.abs(y0 - y1 + v0.y / 60) < 0.006, 'it stood still or jumped');
  k.run(2); const y = r.body.translation().y; ok(y < 0.06, `it hangs at ${fmt(y)} m`); ok(!phys.awake, 'still awake'); ok(far(rec, at) < 0.2, 'the others moved'); ok(!k.problems.length, k.problems[0]);
});
test('what never came to rest settles as ever', async () => {
  const { k, phys } = await table(), n = k.node('late', [0.6, 1.02, 0.25], k.scene, { prop: true, mass: 0.2, mat: 'cardboard', collider: 'box' }); k.box('body', [0.08, 0.1, 0.08], [0, 0.05, 0], n); const r = phys.adopt(n); r.body.setEnabled(false); k.run(0.2); r.body.setEnabled(true); r.body.wakeUp(); k.run(1); const y = r.body.translation().y; say(`stands at ${fmt(y, 4)} m`); ok(Math.abs(y - 0.92) < 0.003, `${fmt(y)} m`);
});
await run();
