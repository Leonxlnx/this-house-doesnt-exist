// The bubble wand: dip, blow, wave; and the bubbles: they sink, drift with the wind, burst on things and never stay for ever. No graphics card.
//   node app/test/use_soap.test.mjs [part of a name]
import * as THREE from 'three';
import { house, suite } from './interact.kit.mjs';
import { Bubbles } from '../src/fx/soap.js';
import use_soap from '../src/behaviors/use_soap.js';
import use_target from '../src/behaviors/use_target.js';
import use_table from '../src/behaviors/use_table.js';

const { test, ok, run } = suite(), V = (...a) => new THREE.Vector3(...a);
const air = (o = {}) => { const fx = { root: new THREE.Group(), live: new Set(), time: { value: 0 }, sys: { camera: { position: V(0, 1.6, 3) } }, wind: 0, windAt: (p, out) => out.set(fx.wind, 0, 0), ray: () => null, ...o }; fx.b = new Bubbles(fx); fx.go = (s, fn) => { for (let i = 0; i < s * 60; i++) { fx.time.value += 1 / 60; fx.b.update(1 / 60); fn?.(); } }; fx.at = (i) => V(...fx.b.d.slice(i * 14, i * 14 + 3)); return fx; };
test('a bubble flies a metre, sinks slowly and dries', () => {
  const fx = air(), b = fx.b; b.blow({ at: V(0, 1.4, 0), dir: V(0, 0, -1), speed: 1, radius: 0.015, life: 6 }); fx.go(1); const p = fx.at(0); ok(-p.z > 0.4 && -p.z < 0.9, `after a second ${-p.z}`); fx.go(3); const q = fx.at(0), fall = (p.y - q.y) / 3; ok(fall > 0.06 && fall < 0.18, `falls ${fall} m/s`); ok(-q.z < 1.1, `stops: ${-q.z}`); ok(b.mesh.visible && b.geometry.instanceCount === 1, 'drawn'); ok(b.mesh.boundingSphere.containsPoint(q), 'in its bounds'); fx.go(3); ok(b.n === 0 && !b.mesh.visible, 'dried');
});
test('wind takes it along, a wall and a nose end it, never more than forty', () => {
  const fx = air(), b = fx.b; fx.wind = 1.5; b.blow({ at: V(0, 1.4, 0), dir: V(0, 0, -1), life: 20 }); fx.go(3); ok(fx.at(0).x > 3 && fx.at(0).x < 5, `drift ${fx.at(0).x}`);
  fx.ray = (from, dir, l) => { const x = 6, t = (x - from.x) / dir.x; return dir.x > 0 && t >= 0 && t < l ? { distance: t } : null; }; fx.go(3); ok(b.n === 0, 'burst at the wall'); fx.wind = 0; fx.ray = () => null; b.blow({ at: V(0, 1.75, 2.2), dir: V(0, 0, 1), speed: 1.2, radius: 0.02, life: 20 }); fx.go(2.5); ok(b.n === 0, 'on the nose');
  for (let i = 0; i < 90; i++) { b.blow({ at: V(i * 0.01, 1.4, 0), dir: V(0, 0, -1), life: 9 }); fx.go(0.02); } ok(b.n === 40, `${b.n}`); fx.go(1); ok([...b.a[0].array].every(Number.isFinite) && [...b.a[1].array].every(Number.isFinite), 'numbers'); fx.go(12); ok(b.n === 0, 'all gone'); b.dispose(); ok(!fx.live.size && !fx.root.children.length, 'cleaned up');
});
async function yard() {
  const k = await house({ use_soap, use_target, use_table }), made = []; k.sys.fx = { soap: () => ({ blow: (o) => made.push({ ...o, at: o.at.clone(), dir: o.dir.clone() }) }) };
  k.solid('floor', [6, 0.1, 6], [0, -0.05, 0]); k.solid('table', [1, 0.7, 0.6], [0, 0.35, -0.8]);
  const bottle = k.lathe('bottle', [[0, 0], [0.0296, 0], [0.0296, 0.107], [0.0178, 0.119], [0.0166, 0.128], [0, 0.128]], [0.18, 0.7004, -0.62], { prop: true, mass: 0.215, mat: 'liquid_full', collider: 'cylinder', name: 'bubble bottle' }), wand = k.box('wand', [0.022, 0.0045, 0.12], [0, 0.7027, -0.6], k.scene, { prop: true, mass: 0.003, mat: 'plastic', collider: 'box', name: 'bubble wand' });
  k.build(); k.seconds(0.5); return { k, bottle, wand, made };
}
test('dry it does nothing, dipped it gives about ten bubbles, then it is dry again', async () => {
  const { k, bottle, wand, made } = await yard(), b = k.hands.registry.named?.('use_soap')?.[0]; ok(b, 'found by its name'); k.stand(0, 0, [0, 0.7027, -0.6]); k.click(); k.seconds(0.6); ok(k.sys.grab.held === wand, 'in the hand');
  k.look([0, 1.4, -5]); k.frames(3); k.down('Mouse2'); k.seconds(1); k.up('Mouse2'); k.frames(2); ok(!made.length, 'dry');
  k.look([0.18, 0.76, -0.62]); k.seconds(0.6); ok(b.can({ node: bottle }), 'the bottle is known'); k.click('Mouse2'); k.frames(3); ok(b.soap >= 7 && b.soap <= 14, `soap ${b.soap}`); ok(!made.length, 'dipping is not blowing');
  k.look([0, 1.6, -5]); k.seconds(0.4); const wet = b.soap, n0 = made.length; k.down('Mouse2'); k.seconds(6); k.up('Mouse2'); k.frames(3); const blown = made.slice(n0); ok(blown.length >= 1 && blown.length <= wet, `${blown.length} of ${wet}`); ok(b.soap === 0, `left ${b.soap}`);
  ok(blown.every((m) => m.radius > 0.004 && m.radius < 0.022 && m.dir.z < -0.8 && m.at.distanceTo(k.sys.camera.position) < 0.9), 'forwards, from the ring'); ok(!k.problems.length, k.problems[0]);
});
test('it can be put away, and a bottle on its side is empty', async () => {
  const { k, bottle } = await yard(), b = k.hands.registry.named('use_soap')[0]; const r = k.phys.byNode.get(bottle); k.phys.place(bottle, V(0.18, 0.7304, -0.62), new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), Math.PI / 2)); k.frames(4); ok(r && !b.can({ node: bottle }), 'empty'); k.stand(0, 0, [0, 0.7027, -0.6]); k.click(); k.seconds(0.5); const held = k.sys.grab.held; ok(held, 'taken'); k.down('Mouse0'); k.frames(3); k.up('Mouse0'); k.seconds(0.5); ok(!k.problems.length, k.problems[0]); b.dispose();
});
run();
