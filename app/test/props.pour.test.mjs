// Pouring between glasses, mugs, pitchers and bottles with the real hands, physics and liquids. node app/test/props.pour.test.mjs [part of a name]
import { THREE, kitchen, suite } from './kitchen.kit.mjs';
import pour, { headFor, profileOf, tiltFor } from '../src/behaviors/pour.js';
import cookpot from '../src/behaviors/cookpot.js';
import { thermalOf } from '../src/behaviors/kitchen_util.js';

const { test, ok, near, say, run } = suite();
const cup = (r, h, t = 0.003) => [[0, 0], [r, 0], [r, h], [r - t, h], [r - t, t], [0, t]];
const GLASS = { capacity: 0.33, inner: [0.032, 0.034, 0.135], base: 0.004 }, JUG = { capacity: 1.8, inner: [0.055, 0.055, 0.2], base: 0.005, content: 'water' }, BOTTLE = { capacity: 0.75, inner: [0.035, 0.0095, 0.29], base: 0.005, content: 'wine' };
/** Counter 0.92 high in front of a person at z = 0. */
async function scene(make, look = [0, 0.95, -0.62]) {
  const k = await kitchen({ pour, cookpot }, { fx: 'real' }); k.solid('counter', [2.4, 0.92, 0.64], [0, 0.46, -0.72], 'stone'); const P = {};
  P.glass = (name, x, z, level = 0, more = {}) => (P[name] = k.lathe(name, cup(0.036, 0.139), [x, 0.9205, z], { prop: true, mass: 0.25, mat: 'glass', name, behavior: 'pour', container: { ...GLASS, content: 'water', level, ...more } }));
  P.jug = (name, x, z, level) => { const g = (P[name] = k.lathe(name, cup(0.058, 0.205), [x, 0.9205, z], { prop: true, mass: 0.8, mat: 'glass', name, behavior: 'pour', container: { ...JUG, level } })); k.node('spout', [-0.07, 0.2, 0], g, { part: 'spout' }); return g; };
  P.bottle = (name, x, z, level, more = {}, cap = true) => { const g = (P[name] = k.lathe(name, [[0, 0], [0.037, 0], [0.037, 0.19], [0.0125, 0.23], [0.0125, 0.295], [0, 0.295]], [x, 0.9205, z], { prop: true, mass: 0.5, mat: 'glass', name, behavior: 'pour', container: { ...BOTTLE, level, ...more } })); if (cap) { const n = k.node('cap', [0, 0.296, 0], g, { part: 'cap' }); k.box('cap_mesh', [0.026, 0.016, 0.026], [0, 0.002, 0], n); } return g; };
  P.of = (name) => k.hands.registry.byNode.get(P[name])[0]; P.sum = (...l) => l.reduce((s, n) => s + (P.of(n).liquid?.litres ?? 0), 0); await make(k, P); k.build(); k.seconds(0.4); k.stand(0, 0, look); return [k, P];
}
const take = (k, node, look) => { k.sys.grab.take(node); k.seconds(0.9); if (look) k.look(look); k.frames(4); };

test('the tilt that starts to pour', async () => {
  const [k, P] = await scene((k, P) => { P.jug('jug', 0, -0.6, 0.8); }), l = P.of('jug').fill(), V = l.vessel, r = l.spout.length + V.rim, y = V.y1 - l.spout.drop, h = headFor(6e-5, V.rim, true, 1), full = tiltFor(V, l.m3, r, y, h) * 57.3, low = tiltFor(V, 0.0003, r, y, h) * 57.3;
  say('head mm', (h * 1000).toFixed(1), 'tilt 80 %', full.toFixed(0), 'tilt 17 %', low.toFixed(0)); ok(full > 12 && full < 45, `full ${full}`); ok(low > 65 && low < 95, `low ${low}`); ok(profileOf(BOTTLE).length === 7, 'bottle has a neck'); k.clean();
});
test('hold the right button: the glass fills, stops before the rim, nothing beside it', async () => {
  const [k, P] = await scene((k, P) => { P.jug('jug', 0.35, -0.6, 0.8); P.glass('a', 0, -0.62); }), j = P.of('jug'), g = P.of('a'); take(k, P.jug = P.jug && k.scene.getObjectByName('jug'), [0, 1.0, -0.62]); const all = j.liquid.litres;
  ok(k.sys.grab.target?.node === k.scene.getObjectByName('a'), `aims at ${k.sys.grab.target?.node?.name}`); k.down('Mouse2'); let first = 0, t = 0, top = 0; while (t < 14) { k.seconds(0.1); t += 0.1; if (!first && g.liquid.litres > 0.004) first = t; top = Math.max(top, j.th); }
  const got = g.liquid.litres, spilt = all - got - j.liquid.litres; say('starts after', first.toFixed(1), 's, level', g.liquid.level.toFixed(2), 'spilt ml', (spilt * 1000).toFixed(1), 'tilt', (top * 57.3).toFixed(0)); ok(first > 0.3 && first < 2.5, `first drop after ${first}`); near(g.liquid.level, 0.88, 0.05, 'level'); ok(Math.abs(spilt) < 0.002, `beside it ${spilt}`);
  ok(j.phase === 'pour' && !j.liquid.pouring, 'waits without pouring'); k.up('Mouse2'); k.seconds(1); ok(!j.phase && k.sys.grab.held === j.node, `after it: ${j.phase}`); const up = new THREE.Vector3(0, 1, 0).applyQuaternion(j.node.quaternion); ok(up.y > 0.97, `upright ${up.y}`); const p = k.at(g.node); ok(Math.hypot(p.x, p.z + 0.62) < 0.01, `glass was pushed ${p.toArray()}`); k.clean();
});
test('a click pours a glass by itself, a left click on the glass too', async () => {
  const [k, P] = await scene((k, P) => { P.bottle('wine', 0.3, -0.6, 0.95, {}, false); P.glass('a', 0, -0.62); P.glass('b', -0.25, -0.62); }), w = P.of('wine'), a = P.of('a'), b = P.of('b'); let said = 0; k.sys.events.on('poured', (e) => { said++; P.last = e; });
  take(k, w.node, [0, 1.0, -0.62]); k.click('Mouse2'); k.seconds(12); say('a', a.liquid.level.toFixed(2)); near(a.liquid.level, 0.87, 0.06, 'a'); ok(!w.phase && said === 1, `done ${w.phase} ${said}`); near(P.last.litres, a.liquid.litres, 0.01, 'event');
  k.look([-0.25, 1.0, -0.62]); k.frames(4); ok(k.hands.prompt === 'Pour', `prompt ${k.hands.prompt}`); k.click('Mouse0'); k.seconds(14); say('b', b.liquid.level.toFixed(2)); near(b.liquid.level, 0.87, 0.06, 'b'); ok(k.sys.grab.held === w.node, 'bottle still in the hand'); k.clean();
});
test('a cap is screwed off, waits, and comes back when the bottle stands', async () => {
  const [k, P] = await scene((k, P) => { P.bottle('oil', 0.3, -0.6, 0.9); P.glass('a', 0, -0.62); }), w = P.of('oil'), g = P.of('a'); ok(w.shut, 'closed'); take(k, w.node, [0, 1.0, -0.62]); k.down('Mouse2'); k.seconds(0.3); ok(w.phase === 'open' && !g.liquid?.litres, `first the cap: ${w.phase}`); k.seconds(3); ok(w.capPhase === 'away' && g.liquid.litres > 0.02, `${w.capPhase} ${g.liquid.litres}`);
  const c = w.cap.node.getWorldPosition(new THREE.Vector3()).distanceTo(k.sys.camera.position); near(c, 0.53, 0.06, 'cap in the other hand'); k.up('Mouse2'); k.seconds(1); k.look([0.4, 0.92, -0.6]); k.frames(3); k.click('Mouse0'); k.seconds(3.2); ok(!k.sys.grab.held, 'set down'); ok(w.shut && !w.capPhase, `cap ${w.capPhase} ${w.capOff}`); ok(w.cap.node.position.distanceTo(w.cap.p0) < 1e-6 && w.liquid.lid, 'as before'); ok(k.heard('bottle_cap') === 2, `sounds ${k.heard('bottle_cap')}`); k.clean();
});
test('thrown away open: the cap falls for itself, and can be put back on', async () => {
  const [k, P] = await scene((k, P) => { P.bottle('oil', 0.3, -0.6, 0.5); P.glass('a', 0, -0.62); }), w = P.of('oil'); take(k, w.node, [0, 1.0, -0.62]); k.down('Mouse2'); k.seconds(2.5); k.up('Mouse2'); k.seconds(1); k.look([0, 1.2, 3]); k.frames(2); k.sys.grab.toss(0.6); k.seconds(1.5); ok(w.loose && w.capPhase === 'loose', `loose ${w.capPhase}`); const cap = w.loose, before = w.liquid.litres; k.seconds(2.5); ok(cap.position.y < 0.95, `cap at ${cap.position.y}`); say('ran out ml', ((before - w.liquid.litres) * 1000).toFixed(0));
  ok(w.liquid.lid === false, 'open'); k.phys.place(w.node, { x: 0.3, y: 0.9205, z: -0.6 }, { x: 0, y: 0, z: 0, w: 1 }); k.seconds(0.3); k.stand(0, 0, [0.3, 1.1, -0.6]); ok(k.sys.grab.take(cap), 'cap taken'); k.seconds(0.6); k.look([0.3, 1.1, -0.6]); k.frames(3); k.click('Mouse0'); k.seconds(1.5); ok(!w.loose && w.shut && !w.capPhase, `back on: ${w.capPhase}`); k.clean();
});
test('a sip with E, and an empty glass is thrown', async () => {
  const [k, P] = await scene((k, P) => { P.glass('a', 0, -0.62, 0.5); }), g = P.of('a'); take(k, g.node, [0, 1.75, -3]); const l = g.liquid.litres; k.click('KeyE'); k.seconds(3); say('sip ml', ((l - g.liquid.litres) * 1000).toFixed(0)); near(l - g.liquid.litres, 0.024, 0.004, 'sip'); ok(k.heard('sip') === 1 && !g.phase && k.sys.grab.held === g.node, `sip ${k.heard('sip')} ${g.phase}`); let n = 0; while (g.liquid.litres > 0.0015 && n++ < 12) { k.click('KeyE'); k.seconds(2.6); } ok(n < 10, `sips ${n}`);
  k.down('Mouse2'); k.seconds(0.7); k.up('Mouse2'); k.seconds(0.3); ok(!k.sys.grab.held, 'thrown'); k.clean();
});
test('hot coffee warms the mug, water goes into a pot, more than full runs over', async () => {
  const [k, P] = await scene((k, P) => { P.jug('pot', 0.35, -0.6, 0.6); const h = JSON.parse(P.pot.userData.hs); h.container.content = 'coffee'; h.container.celsius = 82; P.pot.userData.hs = JSON.stringify(h); P.glass('a', 0, -0.62); P.pan = k.lathe('pan', cup(0.1, 0.12), [-0.4, 0.9205, -0.62], { prop: true, mass: 1.2, mat: 'metal', behavior: 'cookpot', container: { capacity: 3.4, inner: [0.095, 0.097, 0.115], base: 0.004, content: 'water' } }); }), j = P.of('pot'), T = thermalOf(k.sys);
  take(k, j.node, [0, 1.0, -0.62]); near(T.temperature(j.node), 82, 6, 'pot'); k.click('Mouse2'); k.seconds(9); const mug = T.temperature(P.of('a').node); say('mug', mug.toFixed(0), 'C'); ok(mug > 48 && mug < 80, `mug ${mug}`); ok(P.of('a').liquid.liquid === k.fx.LIQUIDS.coffee, 'coffee in it');
  k.look([-0.4, 0.94, -0.62]); k.frames(4); k.down('Mouse2'); k.seconds(4); k.up('Mouse2'); k.seconds(0.8); const c = k.one('cookpot').liquid?.litres ?? 0; say('pan ml', (c * 1000).toFixed(0)); ok(c > 0.12, `pan ${c}`);
  k.look([0, 1.0, -0.62]); k.frames(4); const full = P.of('a').liquid.level; k.down('Mouse2'); k.seconds(5); k.up('Mouse2'); k.seconds(0.6); ok(P.of('a').liquid.level > 0.97 && full < 0.95, `runs over ${P.of('a').liquid.level}`); k.clean();
});
test('nothing there: no spout, no container numbers, no effects', async () => {
  const k = await kitchen({ pour }, { fx: false }); const n = k.prop('odd', [0.06, 0.1, 0.06], [0.2, 0.001, -0.5], { behavior: 'pour' }); k.build(); k.seconds(0.2); k.stand(0, 0, [0, 0.2, -0.9]); k.sys.grab.take(n); k.seconds(0.5); k.click('KeyE'); k.click('Mouse2'); k.seconds(0.5); k.clean();
});
test('in the middle of it: dropped, thrown, the glass is gone, the bottle is gone', async () => {
  const [k, P] = await scene((k, P) => { P.jug('jug', 0.35, -0.6, 0.8); P.glass('a', 0, -0.62); P.glass('b', -0.25, -0.62); P.bottle('oil', 0.6, -0.6, 0.9); }), j = P.of('jug'), w = P.of('oil'), fine = (what) => { for (const r of k.phys.byNode.values()) { const p = r.body?.translation?.(); if (p) ok(Number.isFinite(p.x + p.y + p.z), what); } };
  take(k, j.node, [0, 1.0, -0.62]); k.down('Mouse2'); k.seconds(2); ok(j.phase === 'pour', j.phase); k.sys.grab.drop(); k.seconds(0.3); k.up('Mouse2'); ok(!j.phase && !j.steer.on, 'dropped'); fine('dropped'); k.seconds(0.5);
  take(k, j.node, [0, 1.0, -0.62]); k.down('Mouse2'); k.seconds(2); k.phys.remove(P.a); k.seconds(1); k.up('Mouse2'); k.seconds(1.2); ok(!j.phase, `glass gone: ${j.phase}`); fine('glass gone'); k.click('Mouse2'); k.click('Mouse2'); k.click('KeyE'); k.click('Mouse0'); k.seconds(1); if (k.sys.grab.held) k.sys.grab.drop(); k.seconds(0.4);
  take(k, w.node, [-0.25, 1.0, -0.62]); k.down('Mouse2'); k.seconds(0.4); k.sys.grab.toss?.(0.4); k.seconds(1); k.up('Mouse2'); ok(!w.phase, 'thrown while the cap comes off'); const caps = [...k.phys.byNode.keys()].filter((n) => n.name === 'cap'); ok(caps.length <= 1, `caps ${caps.length}`); k.phys.remove(w.node); k.seconds(0.5); fine('bottle gone'); k.clean();
});
test('a wine glass gets less, thick things run slowly, a full glass is left alone by a click', async () => {
  const [k, P] = await scene((k, P) => { P.bottle('wine', 0.3, -0.6, 0.9, {}, false); P.glass('a', 0, -0.62, 0, { fill: 0.42 }); P.glass('b', -0.25, -0.62, 0.95); P.bottle('honey', 0.6, -0.6, 0.9, { content: 'honey' }, false); }), w = P.of('wine'), h = P.of('honey'); take(k, w.node, [0, 1.0, -0.62]); k.click('Mouse2'); k.seconds(9); near(P.of('a').liquid.level, 0.43, 0.05, 'wine'); k.look([-0.25, 1.0, -0.62]); k.frames(4); const b0 = P.of('b').liquid.litres, w0 = w.liquid.litres; ok(k.sys.grab.target?.node === P.b && k.hands.prompt !== 'Pour', `prompt ${k.hands.prompt}`); k.click('Mouse2'); k.seconds(4); ok(!w.phase, `click on a full glass: ${w.phase}`); near(P.of('b').liquid.litres, b0, 0.004, 'full glass'); near(w.liquid.litres, w0, 0.004, 'bottle'); ok(k.sys.grab.held === w.node, 'not thrown'); k.sys.grab.drop(); k.seconds(0.4);
  take(k, h.node, [0, 1.0, -0.62]); const l0 = h.liquid.litres; k.down('Mouse2'); k.seconds(5); k.up('Mouse2'); k.seconds(1); say('honey ml in 4 s', ((l0 - h.liquid.litres) * 1000).toFixed(1)); ok(l0 - h.liquid.litres < 0.06, 'honey is slow'); k.clean();
});
run();
