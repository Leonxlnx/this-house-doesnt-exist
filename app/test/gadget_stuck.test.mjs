// A note that sticks at the start: stays on the wall, rides on a door, comes off in the hand. node app/test/gadget_stuck.test.mjs
import { kit, THREE } from './tumble.lib.mjs';
import stuck from '../src/behaviors/gadget_stuck.js';
import { carryStuck, hostOf, stickTo, unstick } from '../src/behaviors/use_common.js';
let bad = 0; const ok = (v, t) => { if (!v) bad++; console.log(`${v ? 'ok  ' : 'FAIL'} ${t}`); };
async function scene(host) {
  const k = await kit(); k.box('col_f', [6, 0.2, 6], [0, -0.1, 0], k.node('floor', [0, 0, 0], k.scene, { mat: 'wood' })); const w = host(k);
  const n = k.node('note', [0.2, 1.4, 0.0005], k.scene, { prop: true, mass: 0.0009, mat: 'paper', collider: 'compound', name: 'note', hang: [0, 0, 0], behavior: 'gadget_stuck' }); k.box('m', [0.076, 0.076, 0.0006], [0, -0.038, 0.001], n); k.box('col_1', [0.072, 0.072, 0.0012], [0, -0.038, 0.0012], n);
  const b = Object.create(stuck); k.sys.THREE ??= THREE; b.setup(n, {}, k.sys); k.hooks.push((h) => { b.fixed(h); carryStuck(k.sys); }); k.go(); k.run(1); return { k, n, w, b };
}
{ const { k, n, w, b } = await scene((k) => { const w = k.node('wall', [0, 0, 0], k.scene, { mat: 'plaster' }); k.box('col_w', [4, 2.6, 0.1], [0, 1.3, -0.05], w); return w; });
  ok(b.host !== null && hostOf(n) !== null, 'the wall is found'); ok(Math.abs(k.pos(n).y - 1.4) < 0.002, `stays up: ${k.pos(n).y.toFixed(4)}`); k.push(n, [0.5, 0, 0]); k.run(1); ok(Math.abs(k.pos(n).y - 1.4) < 0.002 && k.lean(n) < 1, 'does not swing'); ok(!k.sys.tumble.hung.size, 'no nail left');
  k.sys.events.emit('grab', { node: n }); unstick(k.sys, n); k.phys.place(n, new THREE.Vector3(0.2, 1.3, 0.4), k.rec(n).q1.clone()); k.run(3); ok(k.pos(n).y < 0.1, `falls when it was taken and let go: ${k.pos(n).y.toFixed(3)}`); k.run(1); ok(b.left === 0, 'does not search again'); }
{ const { k, n, w, b } = await scene((k) => { const c = k.box('fridge', [0.8, 1.8, 0.6], [0, 0.9, -0.3], k.scene, { prop: true, mass: 90, mat: 'metal', collider: 'box' }); return c; });
  ok(b.host !== null, 'a movable host is found'); const p0 = k.pos(n), q = k.rec(w); k.phys.place(w, q.p1.clone().add({ x: 0.3, y: 0, z: 0.1 }), q.q1.clone()); k.run(0.3); const p1 = k.pos(n); ok(Math.abs(p1.x - p0.x - 0.3) < 0.02 && Math.abs(p1.z - p0.z - 0.1) < 0.02, `moves with it: ${(p1.x - p0.x).toFixed(3)} ${(p1.z - p0.z).toFixed(3)}`); }
{ const { k, n, b } = await scene(() => null); ok(b.host === null && Math.abs(k.pos(n).y - 1.4) < 0.01, 'nothing behind it: it keeps hanging at its point'); }
console.log(bad ? `${bad} failed` : 'all passed'); process.exit(bad ? 1 : 0); void stickTo;
