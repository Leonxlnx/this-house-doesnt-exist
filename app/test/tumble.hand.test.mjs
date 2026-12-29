// Throwing, catching, slipping, carrying a tray, with the real hand. node app/test/tumble.hand.test.mjs [part of a name]
import * as THREE from 'three';
import { house, suite } from './interact.kit.mjs';

const { test, ok, near, say, run } = suite(), f = (x, n = 2) => (+x).toFixed(n);
const MUG = [[0, 0], [0.036, 0], [0.041, 0.004], [0.042, 0.09], [0.0405, 0.0935], [0.0385, 0.09], [0.0375, 0.008], [0, 0.007]];
const THINGS = {
  mug: (k, at) => k.lathe('mug', MUG, at, { prop: true, mass: 0.34, mat: 'ceramic', name: 'mug' }), apple: (k, at) => k.ball('apple', 0.038, [at[0], at[1] + 0.038, at[2]], { prop: true, mass: 0.18, mat: 'food_hard', collider: 'sphere', name: 'apple' }),
  pillow: (k, at) => { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 12)); m.scale.set(0.25, 0.09, 0.25); const n = k.node('pillow', [at[0], at[1] + 0.09, at[2]], k.scene, { prop: true, mass: 0.65, mat: 'fabric', collider: 'hull', name: 'pillow' }); n.add(m); return n; },
  chair: (k, at) => { const n = k.node('chair', at, k.scene, { prop: true, mass: 5.2, mat: 'wood', collider: 'compound', name: 'chair' }); for (const [i, s, p] of [[1, [0.45, 0.04, 0.45], [0, 0.46, 0]], [2, [0.45, 0.4, 0.03], [0, 0.70, 0.21]], [3, [0.04, 0.44, 0.04], [-0.2, 0.22, -0.2]], [4, [0.04, 0.44, 0.04], [0.2, 0.22, -0.2]], [5, [0.04, 0.44, 0.04], [-0.2, 0.22, 0.2]], [6, [0.04, 0.44, 0.04], [0.2, 0.22, 0.2]]]) { k.box('leg' + i, s, p, n); k.box('col_' + i, s, p, n); } return n; },
  plate: (k, at) => k.lathe('plate', [[0, 0.004], [0.05, 0.004], [0.052, 0], [0.058, 0], [0.06, 0.004], [0.08, 0.007], [0.133, 0.022], [0.135, 0.0235], [0.133, 0.025], [0.08, 0.0125], [0.06, 0.0092], [0, 0.0092]], at, { prop: true, mass: 0.55, mat: 'plastic', name: 'plate', collider: 'compound' }),
  ball: (k, at) => k.ball('ball', 0.033, [at[0], at[1] + 0.033, at[2]], { prop: true, mass: 0.06, mat: 'rubber', collider: 'sphere', name: 'ball' }),
};
async function room(fill, { table = true, size = 30 } = {}) { const k = await house(); k.solid('floor', [size, 0.4, size], [0, -0.2, 0]); if (table) k.solid('table', [1.6, 0.04, 0.8], [0, 0.72, -1.2]); const x = fill(k); k.build(); k.stand(0, 0, [0, 0.8, -1]); return [k, x]; }
/** Holds a thing in the hand, looks somewhere, charges for so long and lets go. Returns the speed at which it left. */
function shoot(k, n, look, seconds) { ok(k.sys.grab.take(n), 'cannot take it'); k.seconds(0.9); k.look(look); k.seconds(0.5); k.down('Mouse2'); k.seconds(seconds); k.up('Mouse2'); let i = 0; while (k.sys.grab.held && i++ < 40) k.frame(); ok(!k.sys.grab.held, 'still held'); return k.phys.byNode.get(n); }

test('power: short click = soft toss, long hold = hard throw', async () => {
  const want = { mug: [13.8, 0.9], apple: [15.8, 1.2], pillow: [7, 1.2], chair: [3, 0.6], ball: [17, 1.6] };
  for (const [name, [v, tol]] of Object.entries(want)) { const out = []; for (const t of [0.1, 0.4, 1]) { const [k, n] = await room((k) => THINGS[name](k, [0.1, name === 'chair' ? 0 : 0.7405, name === 'chair' ? -0.55 : -1.0]), { table: name !== 'chair' }); const r = shoot(k, n, [0, 1.75, -12], t); out.push(r.body.linvel()); } const s = out.map((l) => Math.hypot(l.x, l.y, l.z)); say(name, s.map((x) => f(x, 1)).join(' / ')); near(s[2], v, tol, `${name}, full power`); ok(s[0] < 0.55 * s[2] + 0.4 && s[1] > s[0] && s[2] > s[1], `${name} does not grow with the time`); }
});

test('aim: a thrown thing lands where the person looks, near and far', async () => {
  for (const [name, z, y, t] of [['apple', -4, 1.2, 0.5], ['apple', -7, 0.6, 0.9], ['mug', -3, 1.4, 0.35], ['pillow', -3.5, 0.5, 0.7]]) {
    const [k, n] = await room((k) => { k.solid('wall', [6, 3, 0.1], [0, 1.5, z - 0.05]); return THINGS[name](k, [0.1, 0.7405, -1.0]); }), aim = new THREE.Vector3(0.3, y, z); const r = shoot(k, n, aim.toArray(), t); let hit = null; for (let i = 0; i < 90 && !hit; i++) { k.frame(); if (r.p1.z < z + r.radius + 0.06) hit = r.p1.clone(); } ok(hit, `${name} never arrived`); const miss = Math.hypot(hit.x - aim.x, hit.y - aim.y); say(`${name} ${-z} m: ${f(miss)} m off`); ok(miss < 0.3, `${name} misses by ${f(miss)}`);
  }
});

test('spin: a ball has backspin, a mug tumbles, a plate turns flat, a pillow lazily', async () => {
  const w = {}; for (const name of ['ball', 'mug', 'plate', 'pillow']) { const [k, n] = await room((k) => THINGS[name](k, [0.1, 0.7405, -1.0])); const r = shoot(k, n, [0, 1.7, -9], 0.8), a = r.body.angvel(); w[name] = a; say(name, [a.x, a.y, a.z].map((x) => f(x, 1)).join(' ')); }
  ok(w.ball.x > 7, 'ball: backspin turns about +x when it flies along -z'); ok(Math.hypot(w.mug.x, w.mug.y, w.mug.z) > 1.8 && Math.hypot(w.mug.x, w.mug.y, w.mug.z) < 12, 'mug'); ok(Math.abs(w.plate.y) > 5 && Math.abs(w.plate.y) > 2 * Math.hypot(w.plate.x, w.plate.z), 'plate'); ok(Math.hypot(w.pillow.x, w.pillow.y, w.pillow.z) < 5, 'pillow');
});

test('looking down: underhand, softer', async () => {
  const [k, n] = await room((k) => THINGS.apple(k, [0.1, 0.7405, -1.0]), { table: true }); const r = shoot(k, n, [0, 0, -1.9], 1), l = r.body.linvel(), v = Math.hypot(l.x, l.y, l.z); say('speed', f(v, 1)); ok(v < 12.5, 'as hard as overhand');
});

test('caught in the air', async () => {
  const [k, n] = await room((k) => THINGS.ball(k, [0, 1.4, -4]), { table: false }); k.look([0, 1.6, -4]); k.phys.place(n, new THREE.Vector3(0.05, 1.4, -4)); k.phys.impulse(n, new THREE.Vector3(0, 0.06 * 3.1, 0.06 * 6.2)); let caught = null; k.sys.events.on('catch', (e) => { caught = e; }); let i = 0; const r = k.phys.byNode.get(n); while (!caught && i++ < 90) { if (r.p1.distanceTo(k.sys.camera.position) < 1.25 && !k.input.keys.has('Mouse0')) k.down('Mouse0'); k.frame(); } k.up('Mouse0'); ok(caught, 'not caught'); ok(k.sys.grab.held === n, 'not in the hand'); say('caught at', f(caught.speed, 1), 'm/s'); k.seconds(1); ok(k.sys.grab.held === n, 'dropped again'); ok(r.speed < 0.1, 'not calm'); ok(r.p1.distanceTo(k.sys.camera.position) < 0.9, 'far away');
  const [k2, n2] = await room((k) => THINGS.ball(k, [0, 0, -1]), { table: false }); k2.look([0, 1.6, -4]); k2.click(); ok(!k2.sys.grab.held, 'took something from the floor without looking'); void n2;
});

test('heavy things turn slowly and slip when they are jerked away, light ones do not', async () => {
  const lag = {}; for (const name of ['mug', 'chair']) { const [k, n] = await room((k) => THINGS[name](k, [0, name === 'chair' ? 0 : 0.7405, name === 'chair' ? -0.7 : -1.0]), { table: name !== 'chair' }); k.sys.grab.take(n); k.look([0, 1.5, -2]); k.seconds(1.2); const h = k.hands.hand; ok(k.sys.grab.held === n, 'lost before'); let far = 0; k.frames(24, () => { far = Math.max(far, h.front.angleTo(new THREE.Vector3(-Math.sin(k.sys.player.yaw) * Math.cos(k.sys.player.pitch), Math.sin(k.sys.player.pitch), -Math.cos(k.sys.player.yaw) * Math.cos(k.sys.player.pitch)))); return { dx: 14 }; }); lag[name] = (far * 180) / Math.PI; ok(k.sys.grab.held === n, `${name} slipped at a normal turn`); }
  say('behind the view: mug', f(lag.mug, 1), 'chair', f(lag.chair, 1), 'degrees'); ok(lag.mug < 4, 'mug'); ok(lag.chair > lag.mug + 3 && lag.chair < 40, 'chair');
  const [k, n] = await room((k) => THINGS.chair(k, [0, 0, -0.7]), { table: false }); k.sys.grab.take(n); k.look([0, 1.5, -2]); k.seconds(1.2); let lost = false; k.sys.events.on('lost', () => { lost = true; }); k.frames(26, () => ({ dx: 160 })); k.seconds(0.4); say(lost ? 'a chair that is jerked round slips' : 'the chair stays'); ok(lost, 'the chair is glued to the hand');
});

test('a mug on a tray: carried it stays, tilted it slides off', async () => {
  const [k, x] = await room((k) => { const t = k.node('tray', [0, 0.7402, -1.0], k.scene, { prop: true, mass: 0.9, mat: 'wood', collider: 'compound', name: 'tray', hollow: true }); for (const [i, s, p] of [[1, [0.42, 0.012, 0.3], [0, 0.006, 0]], [2, [0.42, 0.012, 0.012], [0, 0.018, 0.144]], [3, [0.42, 0.012, 0.012], [0, 0.018, -0.144]], [4, [0.012, 0.012, 0.3], [0.204, 0.018, 0]], [5, [0.012, 0.012, 0.3], [-0.204, 0.018, 0]]]) { k.box('p' + i, s, p, t); k.box('col_' + i, s, p, t); } return { t, m: THINGS.mug(k, [0.05, 0.7526, -1.0]) }; });
  const on = () => { const p = x.t.worldToLocal(k.at(x.m)); return Math.abs(p.x) < 0.25 && Math.abs(p.z) < 0.18 && p.y > -0.02 && p.y < 0.12; }; k.seconds(0.4); k.sys.grab.take(x.t); k.seconds(1.8); ok(k.sys.grab.held === x.t, 'tray not held'); ok(on(), 'the mug fell while lifting'); k.input.move.y = -1; k.seconds(1.2, (i) => ({ dx: 5 * Math.sin(i / 14) })); k.input.move.y = 0; k.seconds(0.6); ok(on(), 'the mug fell while walking'); say('tray at', f(k.at(x.t).y)); k.sys.grab.tilt(60); k.seconds(2.2); say('tilted', f((Math.acos(new THREE.Vector3(0, 1, 0).applyQuaternion(k.phys.byNode.get(x.t).q1).y) * 180) / Math.PI, 0), 'mug at', x.t.worldToLocal(k.at(x.m)).toArray().map((v) => f(v)).join(' ')); ok(!on(), 'the mug sticks to a tray that is tilted by 60 degrees'); ok(k.sys.grab.held === x.t, 'the tray was dropped');
});

test('a runner is pulled off a table with the hand', async () => {
  const [k, x] = await room((k) => { k.solid('long', [1, 0.04, 2], [2.6, 0.72, -1]); const r = k.box('runner', [0.35, 0.002, 1.7], [2.6, 0.7412, -0.9], k.scene, { prop: true, mass: 0.3, mat: 'fabric', collider: 'box', strip: 14, name: 'table runner' }); return { r, m: k.lathe('vase', MUG, [2.6, 0.7425, -1.35], { prop: true, mass: 0.9, mat: 'ceramic', name: 'vase' }) }; }); k.seconds(0.5); const S = [...k.sys.tumble.strips.values()][0], e = S.links.at(-1), v0 = k.at(x.m); k.stand(2.6, 0.9, [2.6, 0.74, -0.1]); ok(k.sys.grab.take(e.node, e.p1.clone()), 'cannot take the end'); k.seconds(0.4); k.input.move.y = 1; k.input.keys.add('ShiftLeft'); k.look([2.6, 1.1, 6]); k.seconds(2.4); k.input.move.y = 0; k.seconds(0.5); const d = k.at(x.m).distanceTo(v0); say('the end is at', f(e.p1.z), 'the vase moved', f(d)); ok(e.p1.z > 1, 'the cloth did not come along'); ok(S.links.every((l) => Number.isFinite(l.p1.x) && l.p1.y > -0.05), 'the cloth broke');
});
run();
