// Holding, putting down, throwing, carrying. node app/test/interact.hand.test.mjs [part of a name]
import * as THREE from 'three';
import { house, suite } from './interact.kit.mjs';

const { test, ok, near, say, run } = suite(), f = (x, n = 3) => (+x).toFixed(n);
const MUG = [[0, 0], [0.036, 0], [0.041, 0.004], [0.042, 0.09], [0.0405, 0.0935], [0.0385, 0.09], [0.0375, 0.008], [0, 0.007]];
const BOWL = [[0, 0.003], [0.03, 0.003], [0.032, 0], [0.036, 0], [0.038, 0.004], [0.085, 0.03], [0.12, 0.075], [0.121, 0.0775], [0.118, 0.077], [0.082, 0.035], [0.038, 0.0095], [0, 0.0085]];
const upright = (n) => new THREE.Vector3(0, 1, 0).applyQuaternion(n.getWorldQuaternion(new THREE.Quaternion())).y;

/** Floor and a table, top at 0.74, in front of the person. */
async function room(fill, { table = true } = {}) {
  const k = await house(); k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); if (table) k.solid('table', [1.6, 0.04, 0.8], [0, 0.72, -1.2]); const x = fill(k); k.build(); k.stand(0, 0, [0, 0.8, -1]); return [k, x];
}
const mug = (k, at = [0.1, 0.7405, -1.1]) => k.lathe('mug', MUG, at, { prop: true, mass: 0.34, mat: 'ceramic', breakable: true, name: 'mug' });

test('click picks a mug up, it follows the hand', async () => {
  const [k, m] = await room(mug); k.look([0.1, 0.79, -1.1]); k.frames(2);
  ok(k.hands.aim.target?.kind === 'prop', `target is ${k.hands.aim.target?.kind}`); ok(k.hands.prompt === 'Pick up mug', `prompt "${k.hands.prompt}"`);
  k.click(); ok(k.sys.grab.held === m, 'not in the hand'); k.seconds(1.2); const r = k.phys.byNode.get(m), gap = k.hands.hand.pos.distanceTo(k.hands.hand.where(new THREE.Vector3())); say('gap', f(gap, 4), 'speed', f(r.speed, 4));
  near(gap, 0, 0.012, 'distance to the hand'); ok(upright(m) > 0.99, 'upright'); ok(r.speed < 0.02, 'calm');
  // walking and turning: it stays in the hand
  let far = 0; k.input.move.y = -1; k.seconds(1.5, (i) => { far = Math.max(far, k.hands.hand.pos.distanceTo(k.hands.hand.where(new THREE.Vector3()))); return { dx: i < 45 ? 14 : -14 }; }); k.input.move.y = 0; say('largest lag', f(far)); ok(far < 0.09, 'lags too far while turning'); ok(k.sys.grab.held === m, 'lost while walking');
});

test('puts it down where the person looks', async () => {
  const [k, m] = await room(mug); k.look([0.1, 0.79, -1.1]); k.frames(2); k.click(); k.seconds(0.6); const spot = [-0.3, 0.74, -1.25]; k.look(spot); k.seconds(0.3); k.click(); k.seconds(1.6);
  ok(!k.sys.grab.held, 'still in the hand'); const p = k.at(m); say('at', p.toArray().map((x) => f(x)).join(' ')); near(p.x, spot[0], 0.03, 'x'); near(p.z, spot[2], 0.03, 'z'); near(p.y, 0.74, 0.004, 'height'); ok(upright(m) > 0.999, 'stands'); ok(m.visible && m.parent, 'broke');
  const r = k.phys.byNode.get(m); k.seconds(2); ok(r.body.isSleeping(), 'sleeps');
});

test('putDown from code sets its own goal: carried there, not dropped', async () => {
  // a behaviour calls it from its update, after the hand had its turn in this picture: the next physics step already has to know where to go. A hand that is quite still would else believe it had arrived
  const [k, m] = await room(mug); k.look([0.1, 0.79, -1.1]); k.frames(2); k.click(); k.seconds(2.5); const from = k.at(m), spot = new THREE.Vector3(-0.2, 0.74, -1.2); ok(k.sys.grab.putDown(spot, new THREE.Vector3(0, 1, 0)), 'refused'); k.frame(); ok(k.sys.grab.held === m, 'dropped in the first picture');
  let n = 0, lowest = 1, fast = 0; k.frames(90, () => { if (k.sys.grab.held) n++; lowest = Math.min(lowest, k.at(m).y); fast = Math.max(fast, k.phys.byNode.get(m).speed ?? 0); }); const p = k.at(m); say('from', from.toArray().map((x) => f(x)).join(' '), 'to', p.toArray().map((x) => f(x)).join(' '), 'in', n, 'pictures, fastest', f(fast, 2));
  ok(!k.sys.grab.held, 'never let go'); near(p.x, spot.x, 0.01, 'x'); near(p.z, spot.z, 0.01, 'z'); near(p.y, 0.74, 0.004, 'height'); ok(lowest > 0.735, 'fell through the table'); ok(upright(m) > 0.999, 'stands'); ok(fast < 5.5, `too fast: ${fast}`); ok(n < 26, `takes ${n} pictures`);
});

/** A box shaped thing on the table, and what of two boxes lies inside each other (metres, 0: apart). */
const block = (k, name, size, at, mass = 0.5, hs = {}) => k.box(name, size, [at[0], 0.7405 + size[1] / 2, at[1]], undefined, { prop: true, mass, mat: 'wood', collider: 'box', name, ...hs });
const inside = (a, b) => { let d = 0; for (const x of a.colliders) for (const y of b.colliders) { const c = x.contactCollider(y, 0); if (c) d = Math.max(d, -c.distance); } return d; };

test('put down: exactly where the cross is, upright, at rest within a third of a second', async () => {
  const LIST = { mug: [[0.117, 0.096, 0.083], 0.34], book: [[0.22, 0.026, 0.301], 1.2], phone: [[0.076, 0.009, 0.158], 0.19, { grip: { rot: [68, 0, 0], dist: 0.34 } }], spoon: [[0.032, 0.013, 0.158], 0.04], bottle: [[0.075, 0.3, 0.075], 1.2], candle: [[0.022, 0.2, 0.022], 0.06], broom: [[0.063, 0.881, 0.062], 0.46], box: [[0.4, 0.3, 0.3], 2.6] };
  for (const [name, [size, mass, hs]] of Object.entries(LIST)) {
    const [k, n] = await room((k) => block(k, name, size, [0.3, -1.1], mass, hs)), r = k.phys.byNode.get(n); ok(k.sys.grab.take(n), 'not taken'); k.look([-0.1, 0.74, -1.2]); k.seconds(1.4); const p = k.hands.aim.surface.point.clone(); k.click('Mouse0', 3); let t = 0; while (k.sys.grab.held && t < 90) { k.frame(); t++; } let still = -1; const at = new THREE.Vector3(), to = r.p1.clone(), c0 = new THREE.Vector3(); c0.copy(r.bc).applyQuaternion(r.q1).add(r.p1); k.frames(20, (i) => { if (still < 0 && r.lv.length() < 0.02 && r.wv.length() < 0.1) still = i; else if (r.lv.length() > 0.03) still = -1; }); at.copy(r.bc).applyQuaternion(r.q1).add(r.p1);
    const miss = Math.hypot(at.x - p.x, at.z - p.z), low = Math.min(...[0, 1, 2, 3, 4, 5, 6, 7].map((i) => new THREE.Vector3(i & 1 ? r.bh.x : -r.bh.x, i & 2 ? r.bh.y : -r.bh.y, i & 4 ? r.bh.z : -r.bh.z).add(r.bc).applyQuaternion(r.q1).add(r.p1).y)); say(`${name} ${f(1000 * miss, 1)} mm off, down in ${f(t / 60, 2)} s, still after ${f(Math.max(still, 0) / 60, 2)} s`);
    ok(!k.sys.grab.held, `${name} still in the hand`); ok(miss < 0.004, `${name} ${f(1000 * miss, 1)} mm beside the cross`); near(low, 0.74, 0.003, `${name} height`); ok(still >= 0 && still <= 20, `${name} does not rest`); ok(t <= 33, `${name} takes ${t} pictures`); if (!['candle', 'broom'].includes(name)) ok(upright(n) > 0.999, `${name} is not upright`); void to;
  }
});

test('put down: beside what stands there already, never into it, and a full table is refused', async () => {
  const [k, x] = await room((k) => ({ vase: block(k, 'vase', [0.1, 0.25, 0.1], [0, -1.15], 1), mug: block(k, 'mug', [0.11, 0.1, 0.09], [0.5, -1.1], 0.34) })), r = k.phys.byNode.get(x.mug), v = k.phys.byNode.get(x.vase), was = v.p1.clone(); k.sys.grab.take(x.mug); k.look([0.075, 0.74, -1.12]); k.seconds(1.2); const p = k.hands.aim.surface.point.clone(); k.click('Mouse0', 3); k.seconds(1); const d = Math.hypot(k.at(x.mug).x - p.x, k.at(x.mug).z - p.z);
  say(`${f(100 * d, 1)} cm beside, ${f(1000 * inside(r, v), 1)} mm inside, vase moved ${f(1000 * v.p1.distanceTo(was), 1)} mm`); ok(!k.sys.grab.held, 'still in the hand'); ok(d > 0.01 && d < 0.125, 'not beside'); ok(inside(r, v) < 0.0005, 'inside the vase'); ok(v.p1.distanceTo(was) < 0.002, 'pushed the vase'); ok(upright(x.mug) > 0.999, 'mug fell');
  const [k2, y] = await room((k) => { const l = []; for (let i = -3; i < 4; i++) for (let j = -2; j < 3; j++) l.push(block(k, `jar${i}_${j}`, [0.07, 0.12, 0.07], [i * 0.1, -1.15 + j * 0.1], 0.4)); return { l, mug: block(k, 'mug', [0.11, 0.1, 0.09], [0.65, -1.1], 0.34) }; }); const said = []; k2.sys.ui = { note: (t) => said.push(t) }; k2.sys.grab.take(y.mug); k2.look([0.05, 0.74, -1.1]); k2.seconds(1.2); const s = k2.hands.aim.surface; k2.click('Mouse0', 3); k2.seconds(0.6); say('looking at', s.rec?.node?.name, 'normal', f(s.normal.y, 1), 'said', said[0]); if (s.normal.y > 0.9) { ok(k2.sys.grab.held === y.mug, 'let go although nothing is free'); ok(said[0] === 'No room there', 'says nothing'); }
});

test('holding the button carries, letting go drops', async () => {
  const [k, m] = await room(mug); k.look([0.1, 0.79, -1.1]); k.frames(2); k.down('Mouse0'); k.frames(30, () => ({ dy: -4 })); ok(k.sys.grab.held === m, 'not carried'); k.up('Mouse0'); k.frames(2); ok(!k.sys.grab.held, 'not dropped');
});

test('a throw has the speed of the arm and goes where the person looks', async () => {
  const [k, b] = await room((k) => k.ball('ball', 0.06, [0.1, 0.8005, -1.1], { prop: true, mass: 0.12, mat: 'rubber', collider: 'sphere', name: 'ball' })); k.look([0.1, 0.8, -1.1]); k.frames(2); k.click(); k.seconds(0.7);
  k.look([0, 1.7, -6]); k.seconds(0.4); k.down('Mouse2'); k.seconds(1); k.up('Mouse2'); let v = 0; k.frames(12, () => { v = Math.max(v, k.phys.byNode.get(b).lv.length()); }); const lv = k.phys.byNode.get(b).lv; say('speed', f(v, 2), 'direction', lv.clone().normalize().toArray().map((x) => f(x, 2)).join(' '));
  ok(!k.sys.grab.held, 'still held'); near(v, 15.8, 1.2, 'speed'); ok(lv.z < 0 && Math.abs(lv.x) < 0.12 * -lv.z, 'goes forward');
});

test('a bowl keeps its fruit while it is carried', async () => {
  const [k, x] = await room((k) => { const b = k.lathe('bowl', BOWL, [0, 0.7405, -1.1], { prop: true, mass: 0.7, mat: 'ceramic', name: 'bowl', collider: 'compound' }), fruit = [];
    for (let i = 0; i < 3; i++) { const a = i * 2.1; fruit.push(k.ball('apple' + i, 0.034, [Math.cos(a) * 0.042, 0.8 + i * 0.005, -1.1 + Math.sin(a) * 0.042], { prop: true, mass: 0.17, mat: 'food_hard', collider: 'sphere', name: 'apple' })); } return { b, fruit }; });
  const T = k.phys.recOf(x.b), inside = () => x.fruit.filter((n) => { const p = x.b.worldToLocal(k.at(n)); return Math.hypot(p.x, p.z) < 0.13 && p.y > -0.02 && p.y < 0.16; }).length;
  k.seconds(0.5); ok(inside() === 3, `${inside()} apples before lifting`); ok(k.sys.grab.take(x.b), 'take'); k.seconds(1.8);
  say('lifted to', f(k.at(x.b).y), 'load force', f(k.hands.hand.lift, 1)); ok(inside() === 3, `only ${inside()} apples after lifting`); ok(k.at(x.b).y > 0.84, 'not lifted'); near(k.hands.hand.pos.y, k.hands.hand.where(new THREE.Vector3()).y, 0.02, 'sags'); ok(upright(x.b) > 0.99, 'tilts'); ok(T.held, 'held flag');
  k.input.move.y = -1; k.seconds(1.2, (i) => ({ dx: 8 * Math.sin(i / 12) })); k.input.move.y = 0; k.seconds(0.8); ok(inside() === 3, `only ${inside()} apples after walking`);
});

test('what lies on it or in it stays there: quick turns, put down, and what only stands beside it is no load', async () => {
  // before: on the way down the mug fell through the tray and the apples through the bowl onto the floor, and a quick look round threw them off
  const box = (k, name, size, at, mass, mat = 'paper') => block(k, name, size, at, mass, { mat });
  const tray = (k) => { const t = k.node('tray', [0.4, 0.7402, -1.1], k.scene, { prop: true, mass: 0.9, mat: 'wood', collider: 'compound', name: 'tray' }); for (const [i, s, p] of [[1, [0.42, 0.012, 0.3], [0, 0.006, 0]], [2, [0.42, 0.012, 0.012], [0, 0.018, 0.144]], [3, [0.42, 0.012, 0.012], [0, 0.018, -0.144]], [4, [0.012, 0.012, 0.3], [0.204, 0.018, 0]], [5, [0.012, 0.012, 0.3], [-0.204, 0.018, 0]]]) { k.box('p' + i, s, p, t); k.box('col_' + i, s, p, t); } return { t, on: [mug(k, [0.45, 0.7526, -1.1])] }; };
  const bowl = (k) => ({ t: k.lathe('bowl', BOWL, [0.4, 0.7405, -1.1], { prop: true, mass: 0.7, mat: 'ceramic', name: 'bowl', collider: 'compound' }), on: [0, 1, 2].map((i) => k.ball('apple' + i, 0.034, [0.4 + Math.cos(i * 2.1) * 0.042, 0.8 + i * 0.005, -1.1 + Math.sin(i * 2.1) * 0.042], { prop: true, mass: 0.17, mat: 'food_hard', collider: 'sphere', name: 'apple' })) });
  const books = (k) => { const t = box(k, 'lower', [0.22, 0.026, 0.301], [0.4, -1.1], 1.2), u = box(k, 'upper', [0.2, 0.024, 0.26], [0.41, -1.1], 0.9); u.position.y += 0.0265; return { t, on: [u], beside: box(k, 'vase', [0.05, 0.25, 0.05], [0.565, -1.1], 0.5, 'ceramic') }; };
  for (const [name, make] of [['tray', tray], ['bowl', bowl], ['books', books]]) {
    const [k, x] = await room(make); k.look([0.4, 0.76, -1.1]); k.seconds(0.5); const at = () => x.on.map((n) => x.t.worldToLocal(k.at(n))), was = at(); ok(k.sys.grab.take(x.t), 'not taken'); const h = k.hands.hand; ok(h.on.length === x.on.length, `${name}: ${h.on.length} things on it instead of ${x.on.length}`); k.seconds(0.6);
    const turn = (yaw, pitch) => { const a = [k.sys.player.yaw, k.sys.player.pitch]; k.frames(12, (i) => { const u = (i + 1) / 12, s = u * u * (3 - 2 * u); k.sys.player.yaw = a[0] + (yaw - a[0]) * s; k.sys.player.pitch = a[1] + (pitch - a[1]) * s; }); };
    turn(-1.7, 0); k.seconds(0.3); turn(1.4, -0.3); k.seconds(0.3); turn(0.2, -0.65); k.seconds(1); const slid = Math.max(...at().map((p, i) => p.distanceTo(was[i]))); ok(slid < 0.02, `${name}: slid by ${f(100 * slid, 1)} cm in quick turns`);
    k.look([-0.2, 0.74, -1.12]); k.seconds(1); const c = k.hands.aim.surface.point.clone(); k.click('Mouse0', 3); let n = 0; while (k.sys.grab.held && n++ < 60) k.frame(); k.seconds(0.8); const end = Math.max(...at().map((p, i) => p.distanceTo(was[i]))), r = k.phys.byNode.get(x.t), m = r.bc.clone().applyQuaternion(r.q1).add(r.p1); say(`${name}: slid ${f(1000 * slid, 0)} mm, down in ${n} pictures, at rest ${f(1000 * end, 0)} mm from its spot`);
    ok(!k.sys.grab.held, `${name} still in the hand`); ok(end < 0.025, `${name}: what lay on it is ${f(100 * end, 0)} cm away`); ok(Math.hypot(m.x - c.x, m.z - c.z) < 0.004, `${name} beside the cross`); ok(upright(x.t) > 0.999, `${name} not level`); for (const o of x.on) ok(inside(r, k.phys.byNode.get(o)) < 0.002, `${name}: inside each other`); ok(!k.problems.length, k.problems[0]);
  }
});

test('a chair stays in the hands when one looks round quickly, a tray with tall flowers stays in sight, a big picture goes back on its nail with a click', async () => {
  const swing = (k, by, n) => { const a = k.sys.player.yaw; k.frames(n, (i) => { const u = (i + 1) / n; k.sys.player.yaw = a + by * u * u * (3 - 2 * u); }); };
  const [k, c] = await room((k) => block(k, 'chair', [0.488, 0.781, 0.537], [0, -1.1], 5.2)); ok(k.sys.grab.take(c), 'chair not taken'); k.sys.player.teleport(new THREE.Vector3(2.4, 0, 1.5), 0, 0); k.seconds(1.5); let far = 0; for (const by of [Math.PI, -Math.PI, 1.6]) { swing(k, by, 24); k.seconds(1.1, () => { far = Math.max(far, k.hands.hand.pos.distanceTo(k.hands.hand.where(new THREE.Vector3()))); }); ok(k.sys.grab.held === c, 'the chair slipped out of the hands'); } say('chair, furthest from the hand', f(far, 2));
  const [k2, x] = await room((k) => ({ t: block(k, 'tray', [0.47, 0.02, 0.3], [0, -1.1], 1.4), v: k.box('vase', [0.12, 0.5, 0.12], [0.08, 1.0115, -1.1], undefined, { prop: true, mass: 1.2, mat: 'ceramic', collider: 'box', name: 'vase' }) })); k2.seconds(0.3); k2.sys.grab.take(x.t); ok(k2.hands.hand.on.length === 1, 'the vase is not on the tray'); k2.sys.player.teleport(new THREE.Vector3(2.4, 0, 1.5), 0, 0); k2.seconds(2); const cam = k2.sys.camera, T = Math.tan((cam.fov * Math.PI) / 360), p = k2.at(x.t).applyMatrix4(cam.matrixWorld.clone().invert()), low = p.y / -p.z / T / 2; swing(k2, 1.8, 14); k2.seconds(1); const rel = x.t.worldToLocal(k2.at(x.v)); say('tray', f(100 * low, 0), '% below the middle, vase at', rel.toArray().map((q) => f(q, 2)).join(' ')); ok(low > -0.47, 'the tray is out of sight'); ok(Math.hypot(rel.x - 0.08, rel.z) < 0.03 && rel.y > 0.2, 'the vase fell off the tray');
  k2.hands.look(); ok(k2.hands.aim.surface.rec?.node !== x.v, 'one looks at the vase on the tray instead of the table behind it');
  const [k3, n] = await room((k) => { k.solid('wall', [6, 3, 0.1], [0, 1.5, -1.05]); return k.box('pic', [1.2, 0.7, 0.025], [0, 1.5, -0.9865], k.scene, { prop: true, mass: 3.5, mat: 'wood', collider: 'box', hang: [0, 0.01, 0.3], name: 'picture' }); }, { table: false }); k3.seconds(0.4); const H = k3.sys.tumble.hung.get(k3.phys.byNode.get(n)), p0 = k3.at(n); ok(H?.joint, 'does not hang'); k3.sys.grab.take(n); k3.sys.player.teleport(new THREE.Vector3(0.3, 0, 0.6), 0, 0); k3.seconds(1.2); ok(!H.joint && k3.sys.grab.held === n, 'not in the hand'); k3.look([0.1, 1.55, -1]); k3.seconds(0.6); k3.click('Mouse0', 3); let t = 0; while (k3.sys.grab.held && t++ < 80) k3.frame(); k3.seconds(1.5); say('picture back in', t, 'pictures,', f(1000 * k3.at(n).distanceTo(p0), 0), 'mm from its place'); ok(!k3.sys.grab.held, 'still in the hand'); ok(H.joint, 'does not hang on its nail'); ok(k3.at(n).distanceTo(p0) < 0.03, 'hangs somewhere else');
});

test('a pot with tall branches (its weight far below its middle) follows a quick turn without swinging, and does not tip the tray it stands on', async () => {
  const pot = (k, x, z) => { const n = k.node('pot', [x, 0.7535, z], k.scene, { prop: true, mass: 1, mat: 'ceramic', collider: 'compound', name: 'vase' }); k.box('body', [0.11, 0.13, 0.11], [0, 0.065, 0], n); k.box('col_1', [0.11, 0.13, 0.11], [0, 0.065, 0], n); k.box('tip1', [0.02, 0.02, 0.02], [-0.2, 0.46, 0.17], n); k.box('tip2', [0.02, 0.02, 0.02], [0.14, 0.46, -0.13], n); return n; };
  const swing = (k, by) => { const a = k.sys.player.yaw; k.frames(16, (i) => { const u = (i + 1) / 16; k.sys.player.yaw = a + by * u * u * (3 - 2 * u); }); }, away = (k) => k.hands.hand.pos.distanceTo(k.hands.hand.where(new THREE.Vector3()));
  const [k, n] = await room((k) => pot(k, 0, -1.0)); k.seconds(0.3); k.sys.grab.take(n); k.sys.player.teleport(new THREE.Vector3(2.4, 0, 1.5), 0, 0); k.seconds(1.2); swing(k, 2); k.seconds(0.5); let far = 0; k.seconds(1.2, () => { far = Math.max(far, away(k)); }); say('from half a second after the turn on', f(1000 * far, 0), 'mm beside the hand'); ok(k.sys.grab.held === n, 'lost'); ok(far < 0.02, `swings by ${f(far, 2)} m`);
  const [k2, x] = await room((k) => { const t = k.node('tray', [0, 0.7402, -1.1], k.scene, { prop: true, mass: 0.9, mat: 'wood', collider: 'box', name: 'tray' }); k.box('plate', [0.47, 0.012, 0.3], [0, 0.006, 0], t); return { t, v: pot(k, -0.15, -1.13) }; }); k2.seconds(0.3); k2.sys.grab.take(x.t); ok(k2.hands.hand.on.length === 1, 'the pot is not on the tray'); k2.sys.player.teleport(new THREE.Vector3(2.4, 0, 1.5), 0, 0); k2.seconds(1.2); const was = x.t.worldToLocal(k2.at(x.v)); let up = 1; for (const by of [2.2, -2.4]) { swing(k2, by); k2.seconds(0.8, () => { up = Math.min(up, upright(x.t)); }); } const slid = x.t.worldToLocal(k2.at(x.v)).distanceTo(was); say('tray tipped by', f((Math.acos(Math.min(1, up)) * 180) / Math.PI, 1), 'degrees, the pot slid', f(1000 * slid, 0), 'mm'); ok(up > 0.98, 'the pot tips the tray'); ok(slid < 0.03, 'the pot slides on the tray');
});

test('a chair whose back is near the eye shows a quarter of the picture, also when one looks down (its box has air in the upper far corner)', async () => {
  const P = [[[0.45, 0.04, 0.45], [0, 0.46, 0]], [[0.45, 0.33, 0.03], [0, 0.61, 0.21]], ...[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([x, z]) => [[0.04, 0.44, 0.04], [x * 0.2, 0.22, z * 0.2]])], [k, n] = await room((k) => { const n = k.node('chair', [0, 0, -0.9], k.scene, { prop: true, mass: 5.2, mat: 'wood', collider: 'compound', name: 'chair' }); P.forEach(([s, p], i) => { k.box('m' + i, s, p, n); k.box('col_' + i, s, p, n); }); return n; }, { table: false }); k.look([0, 0.6, -0.9]); k.seconds(0.3); k.sys.grab.take(n); const got = [];
  for (const pitch of [0, -0.3]) { k.sys.player.pitch = pitch; k.seconds(1.3); const c = k.sys.camera, M = c.matrixWorld.clone().invert().multiply(n.matrixWorld), T = Math.tan((c.fov * Math.PI) / 360); let top = -99; for (const [s, p] of P) for (let i = 0; i < 8; i++) { const q = new THREE.Vector3(p[0] + (i & 1 ? 0.5 : -0.5) * s[0], p[1] + (i & 2 ? 0.5 : -0.5) * s[1], p[2] + (i & 4 ? 0.5 : -0.5) * s[2]).applyMatrix4(M); top = Math.max(top, (50 * q.y) / -q.z / T); } got.push(top); } say('upper edge', got.map((x) => f(x, 1)).join(' '), '% from the middle (-50 = lower edge)'); for (const x of got) near(x, -25, 2, 'upper edge');
});

test('a chair is heavy: it hangs at the hand and stays calm', async () => {
  const [k, c] = await room((k) => { const n = k.node('chair', [0, 0, -0.75], k.scene, { prop: true, mass: 7, mat: 'wood', collider: 'compound', name: 'chair' }); for (const [i, s, p] of [[1, [0.45, 0.04, 0.45], [0, 0.46, 0]], [2, [0.45, 0.45, 0.03], [0, 0.72, -0.21]], [3, [0.04, 0.44, 0.04], [-0.2, 0.22, -0.2]], [4, [0.04, 0.44, 0.04], [0.2, 0.22, -0.2]], [5, [0.04, 0.44, 0.04], [-0.2, 0.22, 0.2]], [6, [0.04, 0.44, 0.04], [0.2, 0.22, 0.2]]]) { k.box('m' + i, s, p, n); k.box('col_' + i, s, p, n); } return n; }, { table: false });
  k.look([0, 0.9, -0.96]); k.frames(2); ok(k.hands.aim.target?.node === c, `target ${k.hands.aim.target?.node?.name}`); k.down('Mouse0'); k.frames(3); ok(k.sys.grab.held === c, 'not taken'); k.look([0, 1.45, -1.2]); let top = 0; k.seconds(2.5, () => { top = Math.max(top, k.phys.byNode.get(c).speed ?? 0); }); const r = k.phys.byNode.get(c); say('fastest', f(top, 2), 'speed after 2.5 s', f(r.speed, 3), 'height', f(k.at(c).y), 'upright', f(upright(c), 2));
  ok(top < 4, 'shoots away'); ok(r.speed < 0.15, 'does not calm down'); ok(k.at(c).y > 0.05, 'not lifted'); k.up('Mouse0'); k.seconds(2.5); ok(!k.sys.grab.held, 'dropped'); ok(k.at(c).y < 0.5, 'falls');
});

test('nothing goes through the wall, and what is stuck behind something is let go', async () => {
  const [k, m] = await room((k) => { k.solid('wall', [4, 2.6, 0.1], [0, 1.3, -1.9]); return mug(k); }); k.look([0.1, 0.79, -1.1]); k.frames(2); k.click(); k.look([0, 1.5, -1.8]); k.input.move.y = 1; k.sys.player.teleport(new THREE.Vector3(1.4, 0, 0), 0, 0); k.seconds(0.4); k.input.move.y = 1; k.seconds(2); k.input.move.y = 0; k.seconds(0.4); const p = k.at(m); say('player z', f(k.sys.player.position.z), 'mug', p.toArray().map((x) => f(x)).join(' ')); ok(p.z > -1.85, 'in the wall'); ok(k.sys.grab.held === m || p.y < 1, 'floating');
});

test('turning, tilting and looking closely', async () => {
  const [k, m] = await room(mug); k.look([0.1, 0.79, -1.1]); k.frames(2); k.click(); k.seconds(0.5); const yaw = k.sys.player.yaw; k.down('KeyR'); k.frames(40, () => ({ dx: 0, dy: 5 })); k.up('KeyR'); k.seconds(0.5); say('upright after turning', f(upright(m), 2)); near(k.sys.player.yaw, yaw, 0.01, 'the view stays'); near(upright(m), Math.cos(200 * 0.0075), 0.12, 'turned');
  k.sys.grab.turn(0, -200); k.seconds(0.5); k.sys.grab.tilt(70); k.seconds(0.8); near(upright(m), Math.cos((70 * Math.PI) / 180), 0.06, 'tilt'); k.sys.grab.tilt(0); k.down('KeyQ'); k.seconds(0.7); const d = k.at(m).distanceTo(k.sys.camera.position); say('close', f(d)); ok(d < 0.36, 'not close');
});
run();
