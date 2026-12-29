// Remote on the car keys: its four buttons reach the car (car_fob.js). node app/test/house.carfob.test.mjs [part of a name]
import { kitchen, suite } from './kitchen.kit.mjs';
import car_fob from '../src/behaviors/car_fob.js';

const { test, ok, run } = suite(), calls = [];
/** A car that only writes down what it is asked for. */
const car = { name: 'car', setup(node, hs, sys) { this.sys = sys; this.node = node; this.j = {}; this.hazard = false; this.horn = false; this.gate = { open01: 0, min: 0, max: 76, locked: true, unlock() { this.locked = false; calls.push('gate unlock'); }, target(v) { if (!this.locked) { this.open01 = v / 76; calls.push('gate ' + v); } } }; }, lock(on) { calls.push(on ? 'lock' : 'unlock'); }, joint(n) { return n === 'tailgate' ? this.gate : null; } };
async function hall(z = -8, withCar = true) {
  calls.length = 0; const k = await kitchen({ car_fob, car }, { fx: false }); k.solid('wall', [2, 2.6, 0.1], [0, 1.3, -1.05], 'wood'); const K = k.node('car_keys', [0, 1.4, -0.95], k.scene, { behavior: 'car_fob', part: 'car_key', name: 'car keys', body: 'static' }), B = {};
  k.box('ring', [0.03, 0.03, 0.004], [0, 0.02, 0], K); ['btn_lock', 'btn_unlock', 'btn_trunk', 'btn_horn'].forEach((n, i) => { const b = (B[n] = k.node(n, [0, -0.02 - 0.0112 * i, 0.006], K, { joint: 'press', axis: '-z', depth: 0.0006, name: n, feel: 'button', part: n })); k.box(n + '_m', [0.018, 0.009, 0.0014], [0, 0, 0], b); k.box('col_' + n, [0.018, 0.0088, 0.002], [0, 0, 0], b); });
  if (withCar) { const c = k.node('car', [0, 0, z], k.scene, { behavior: 'car', body: 'static' }); k.box('body', [1, 1, 1], [0, 0.5, 0], c); } k.build(); k.seconds(0.6);
  const push = (n) => { const j = k.joint(B[n]); j.finger(true, 0.6); k.seconds(0.12); j.finger(false); k.seconds(0.2); }; return { k, B, push, fob: k.one('car_fob'), car: withCar ? k.one('car') : null };
}
test('lock, unlock, trunk open and shut', async () => { const { push } = await hall(); for (const n of ['btn_lock', 'btn_unlock', 'btn_trunk', 'btn_trunk']) push(n); ok(calls.join() === 'lock,unlock,gate unlock,gate 76,gate 0', calls.join()); });
test('panic: honks in beats, stops at the second press and by itself, gives the hazard lights back', async () => {
  const { k, push, car: c, fob } = await hall(); push('btn_horn'); ok(c.hazard && fob.alarm > 20, 'on'); let turns = 0, was = c.horn; for (let i = 0; i < 40; i++) { k.seconds(0.1); if (c.horn !== was) { turns++; was = c.horn; } } ok(turns >= 7 && turns <= 11, `beats ${turns}`); push('btn_horn'); ok(!c.hazard && !c.horn && !fob.alarm, 'off');
  push('btn_horn'); k.seconds(26); ok(!c.hazard && !c.horn && !fob.alarm, 'after 25 s it is quiet');
});
test('too far away or no car: only a click', async () => { const a = await hall(-34); for (const n of Object.keys(a.B)) a.push(n); ok(!calls.length && !a.fob.alarm, 'far'); const b = await hall(-8, false); for (const n of Object.keys(b.B)) b.push(n); ok(!calls.length && !b.fob.alarm, 'none'); });
test('the car is unloaded while it honks', async () => { const { k, push, car: c, fob } = await hall(); push('btn_horn'); c.node.removeFromParent(); k.seconds(1); ok(!fob.alarm && !c.horn, 'quiet'); });
await run();
